-- 0009_idea_sequence (B43, V2-D64): each idea's place in the one stream of
-- ideas, fixed the first time the idea meets real prices, and each idea's
-- outcome (written by B47). Applied once, in one transaction, by
-- chronos2.mnemosyne.migrate. Never edit this file after it has been applied:
-- add a new migration instead. Depends only on 0002's hypothesis table.
--
-- Both tables use B09's machinery: append-only by trigger for every role,
-- INSERT and SELECT only for chronos_app, a row_hash over every column except
-- seq and row_hash (audit() re-checks it), and one journal line per insert
-- (written by chronos2.mnemosyne.ideas in the same transaction).

-- An idea's place. seq is the place t: 1, 2, 3, ... with no gap, given out by
-- chronos2.mnemosyne.ideas.enter under a lock; passes_before is R, the number
-- of ideas whose outcome had lond_pass true when this one entered. Both are
-- checked again below, so a row written by hand can't jump or skip a place.
CREATE TABLE mnemosyne.idea_sequence (
    hypothesis_id text PRIMARY KEY REFERENCES mnemosyne.hypothesis (hypothesis_id),
    seq           bigint UNIQUE NOT NULL CHECK (seq > 0),
    passes_before bigint NOT NULL CHECK (passes_before >= 0),
    entered_at    timestamptz NOT NULL,
    row_hash      text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.idea_sequence');

-- An idea's outcome: one row per idea at most. A closed idea (dropped before
-- any decision) has lond_pass false, p_idea 1 and no config_hash.
CREATE TABLE mnemosyne.idea_outcome (
    seq           bigserial UNIQUE NOT NULL,
    hypothesis_id text PRIMARY KEY REFERENCES mnemosyne.idea_sequence (hypothesis_id),
    lond_pass     boolean NOT NULL,
    p_idea        float8 NOT NULL CHECK (p_idea >= 0 AND p_idea <= 1),
    config_hash   text,
    reason        text,
    decided_at    timestamptz NOT NULL,
    row_hash      text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.idea_outcome');

-- The next place and the passes so far, checked on every insert: seq must be
-- one more than the highest place, passes_before must equal the passes stored.
-- ideas.enter computes both under the same advisory lock, so this only
-- refuses a row written around it.
CREATE FUNCTION mnemosyne.next_idea_place() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    expected bigint;
    passes   bigint;
BEGIN
    SELECT coalesce(max(seq), 0) + 1 INTO expected FROM mnemosyne.idea_sequence;
    SELECT count(*) INTO passes FROM mnemosyne.idea_outcome WHERE lond_pass;
    IF NEW.seq IS DISTINCT FROM expected OR NEW.passes_before IS DISTINCT FROM passes THEN
        RAISE EXCEPTION 'idea %: place % with % passes before, expected place % with %',
            NEW.hypothesis_id, NEW.seq, NEW.passes_before, expected, passes
            USING ERRCODE = 'check_violation', CONSTRAINT = 'idea_place_gap_free';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER next_idea_place BEFORE INSERT ON mnemosyne.idea_sequence
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.next_idea_place();

GRANT SELECT, INSERT ON mnemosyne.idea_sequence, mnemosyne.idea_outcome TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE mnemosyne.idea_outcome_seq_seq TO chronos_app;

ALTER TABLE mnemosyne.idea_sequence OWNER TO chronos_owner;
ALTER TABLE mnemosyne.idea_outcome OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.next_idea_place() OWNER TO chronos_owner;
