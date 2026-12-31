-- 0005_sealed_looks (B46, V2-D34, V2-D38, V2-D46, V2-D63): one look at the
-- sealed data per chain of linked ideas, kept by the database. Applied once,
-- in one transaction, by chronos2.mnemosyne.migrate. Never edit this file
-- after it has been applied: add a new migration instead.
--
-- Every table uses B09's machinery: append-only by trigger for every role,
-- INSERT and SELECT only for chronos_app, a row_hash over every column except
-- seq and row_hash (audit() re-checks it), and one journal line per insert
-- (written by chronos2.mnemosyne.looks and .store in the same transaction).
--
-- What the database walls off: a second look overlapping one a hypothesis is
-- already covered by (the exclusion constraint on member rows); a look whose
-- range doesn't start at its asset's anchor; a look whose requester isn't
-- among its members; a second reader for a look; a reader that isn't the
-- candidate's strategy and parameters. What it can't: that the member list is
-- the whole chain. That is computed in Python (B18) and audited by
-- chronos2.mnemosyne.looks.audit_looks.

-- The exclusion constraint needs "=" on text inside a GiST index.
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- A data series that begins after the seal (V2-D46): its research window and
-- X, the start of its own sealed block. Registered once, never changed.
CREATE TABLE mnemosyne.series_window (
    seq            bigserial UNIQUE NOT NULL,
    series_key     text PRIMARY KEY CHECK (series_key <> ''),
    asset          text NOT NULL CHECK (asset <> ''),
    research_start timestamptz NOT NULL,
    x_at           timestamptz NOT NULL,
    registered_at  timestamptz NOT NULL,
    row_hash       text NOT NULL,
    CHECK (research_start < x_at)
);
SELECT mnemosyne.make_append_only('mnemosyne.series_window');

-- Where every look at an asset (series_key '') or at a series' own block must
-- start: the protected file's seal date, or the series' X. Stored by the first
-- look, never changed. A plain look's key is '' rather than NULL because "="
-- never matches NULL, so two NULL-keyed looks would never block each other.
CREATE TABLE mnemosyne.seal_anchor (
    seq         bigserial UNIQUE NOT NULL,
    asset       text NOT NULL CHECK (asset <> ''),
    series_key  text NOT NULL,
    anchor_at   timestamptz NOT NULL,
    source      text NOT NULL,
    recorded_at timestamptz NOT NULL,
    row_hash    text NOT NULL,
    PRIMARY KEY (asset, series_key)
);
SELECT mnemosyne.make_append_only('mnemosyne.seal_anchor');

-- A series anchor is that series' registered X, for that series' asset.
CREATE FUNCTION mnemosyne.series_anchor_is_x() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.series_key <> '' AND NOT EXISTS (
        SELECT FROM mnemosyne.series_window
        WHERE series_key = NEW.series_key AND asset = NEW.asset AND x_at = NEW.anchor_at
    ) THEN
        RAISE EXCEPTION 'anchor for series % on %: % is not its registered X',
            NEW.series_key, NEW.asset, NEW.anchor_at
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER series_anchor_is_x BEFORE INSERT ON mnemosyne.seal_anchor
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.series_anchor_is_x();

-- A look: which asset (and series), which range, which edge-check config
-- asked, under which hypothesis and candidate trial, and when. B47 adds the
-- foreign key from edge_config_hash to its edge_config table.
CREATE TABLE mnemosyne.sealed_look (
    seq                bigserial UNIQUE NOT NULL,
    look_id            text PRIMARY KEY,
    edge_config_hash   text NOT NULL,
    hypothesis_id      text NOT NULL REFERENCES mnemosyne.hypothesis (hypothesis_id),
    candidate_trial_id text NOT NULL REFERENCES mnemosyne.trial (trial_id),
    asset              text NOT NULL CHECK (asset <> ''),
    series_key         text NOT NULL,
    look_start         timestamptz NOT NULL,
    look_end           timestamptz NOT NULL,
    taken_at           timestamptz NOT NULL,
    row_hash           text NOT NULL,
    CHECK (look_start < look_end)
);
SELECT mnemosyne.make_append_only('mnemosyne.sealed_look');

-- The anchor rule (V2-D38) and the candidate rule.
CREATE FUNCTION mnemosyne.look_rules() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    anchor timestamptz;
BEGIN
    SELECT anchor_at INTO anchor FROM mnemosyne.seal_anchor
    WHERE asset = NEW.asset AND series_key = NEW.series_key;
    IF anchor IS NULL OR anchor <> NEW.look_start THEN
        RAISE EXCEPTION 'look % on % (series %): its range starts at %, not at the anchor %',
            NEW.look_id, NEW.asset, NULLIF(NEW.series_key, ''), NEW.look_start, anchor
            USING ERRCODE = 'P0001';
    END IF;
    IF NOT EXISTS (
        SELECT FROM mnemosyne.trial
        WHERE trial_id = NEW.candidate_trial_id AND hypothesis_id = NEW.hypothesis_id
    ) THEN
        RAISE EXCEPTION 'look %: candidate trial % does not belong to hypothesis %',
            NEW.look_id, NEW.candidate_trial_id, NEW.hypothesis_id
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER look_rules BEFORE INSERT ON mnemosyne.sealed_look
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.look_rules();

-- One member row per hypothesis a look covers. The exclusion constraint is
-- the wall: no two member rows for the same asset, series and hypothesis
-- whose ranges overlap. Every look at an asset starts at its anchor, so any
-- two overlap. The range is the pair (look_start, look_end), half-open, kept
-- as two timestamptz columns so audit() can re-hash the row.
CREATE TABLE mnemosyne.sealed_look_member (
    seq           bigserial UNIQUE NOT NULL,
    look_id       text NOT NULL REFERENCES mnemosyne.sealed_look (look_id),
    hypothesis_id text NOT NULL REFERENCES mnemosyne.hypothesis (hypothesis_id),
    asset         text NOT NULL,
    series_key    text NOT NULL,
    look_start    timestamptz NOT NULL,
    look_end      timestamptz NOT NULL,
    row_hash      text NOT NULL,
    PRIMARY KEY (look_id, hypothesis_id),
    CONSTRAINT one_look_per_chain EXCLUDE USING gist (
        asset WITH =,
        series_key WITH =,
        hypothesis_id WITH =,
        tstzrange(look_start, look_end, '[)') WITH &&
    )
);
SELECT mnemosyne.make_append_only('mnemosyne.sealed_look_member');

-- A member row repeats its look's asset, series and range exactly.
CREATE FUNCTION mnemosyne.member_is_its_look() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM mnemosyne.sealed_look
        WHERE look_id = NEW.look_id AND asset = NEW.asset AND series_key = NEW.series_key
          AND look_start = NEW.look_start AND look_end = NEW.look_end
    ) THEN
        RAISE EXCEPTION 'member % of look %: asset, series or range differ from the look',
            NEW.hypothesis_id, NEW.look_id
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER member_is_its_look BEFORE INSERT ON mnemosyne.sealed_look_member
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.member_is_its_look();

-- The requester is among the members: checked at commit, so the look and its
-- member rows are written in one transaction.
CREATE FUNCTION mnemosyne.requester_is_a_member() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM mnemosyne.sealed_look_member
        WHERE look_id = NEW.look_id AND hypothesis_id = NEW.hypothesis_id
    ) THEN
        RAISE EXCEPTION 'look %: its requester % is not among its members',
            NEW.look_id, NEW.hypothesis_id
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NULL;
END
$$;
CREATE CONSTRAINT TRIGGER requester_is_a_member
    AFTER INSERT ON mnemosyne.sealed_look
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.requester_is_a_member();

-- The one VERIFICATION trial allowed to read a look's sealed data. The primary
-- key on look_id allows one binding per look (a second: 23505).
CREATE TABLE mnemosyne.sealed_look_reader (
    seq      bigserial UNIQUE NOT NULL,
    look_id  text PRIMARY KEY REFERENCES mnemosyne.sealed_look (look_id),
    trial_id text NOT NULL REFERENCES mnemosyne.trial (trial_id),
    bound_at timestamptz NOT NULL,
    row_hash text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.sealed_look_reader');

-- The reader is a VERIFICATION trial of the candidate's strategy class and
-- parameters (red team F5).
CREATE FUNCTION mnemosyne.reader_is_the_candidate() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM mnemosyne.sealed_look l
        JOIN mnemosyne.trial c ON c.trial_id = l.candidate_trial_id
        JOIN mnemosyne.trial r ON r.trial_id = NEW.trial_id
        WHERE l.look_id = NEW.look_id AND r.kind = 'VERIFICATION'
          AND r.strategy_class = c.strategy_class AND r.params = c.params
    ) THEN
        RAISE EXCEPTION 'look %: trial % is not a VERIFICATION trial of its candidate''s'
            ' strategy class and parameters', NEW.look_id, NEW.trial_id
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER reader_is_the_candidate BEFORE INSERT ON mnemosyne.sealed_look_reader
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.reader_is_the_candidate();

-- A stored footprint's look id (amended 30 Dec, option (a)): one row per
-- trial, beside B11's trial_footprint rather than a column of it, because
-- audit() re-hashes every column and a new one would make every stored
-- footprint a mismatch. Written by store_result with the footprint, in one
-- transaction. It records what was read; the audits judge it.
CREATE TABLE mnemosyne.trial_footprint_look (
    seq      bigserial UNIQUE NOT NULL,
    trial_id text PRIMARY KEY REFERENCES mnemosyne.trial (trial_id),
    look_id  text NOT NULL
        CONSTRAINT trial_footprint_look_look_fkey REFERENCES mnemosyne.sealed_look (look_id),
    row_hash text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.trial_footprint_look');

CREATE FUNCTION mnemosyne.footprint_look_has_a_footprint() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT FROM mnemosyne.trial_footprint WHERE trial_id = NEW.trial_id) THEN
        RAISE EXCEPTION 'trial %: no stored footprint to give a look id', NEW.trial_id
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER footprint_look_has_a_footprint BEFORE INSERT ON mnemosyne.trial_footprint_look
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.footprint_look_has_a_footprint();

GRANT SELECT, INSERT ON
    mnemosyne.series_window, mnemosyne.seal_anchor, mnemosyne.sealed_look,
    mnemosyne.sealed_look_member, mnemosyne.sealed_look_reader, mnemosyne.trial_footprint_look
    TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE
    mnemosyne.series_window_seq_seq, mnemosyne.seal_anchor_seq_seq,
    mnemosyne.sealed_look_seq_seq, mnemosyne.sealed_look_member_seq_seq,
    mnemosyne.sealed_look_reader_seq_seq, mnemosyne.trial_footprint_look_seq_seq
    TO chronos_app;

ALTER TABLE mnemosyne.series_window OWNER TO chronos_owner;
ALTER TABLE mnemosyne.seal_anchor OWNER TO chronos_owner;
ALTER TABLE mnemosyne.sealed_look OWNER TO chronos_owner;
ALTER TABLE mnemosyne.sealed_look_member OWNER TO chronos_owner;
ALTER TABLE mnemosyne.sealed_look_reader OWNER TO chronos_owner;
ALTER TABLE mnemosyne.trial_footprint_look OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.series_anchor_is_x() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.look_rules() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.member_is_its_look() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.requester_is_a_member() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.reader_is_the_candidate() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.footprint_look_has_a_footprint() OWNER TO chronos_owner;
