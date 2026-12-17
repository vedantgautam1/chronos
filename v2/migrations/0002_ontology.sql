-- 0002_ontology (B10): hypotheses, trials and what happened to each trial.
-- Applied once, in one transaction, by chronos2.mnemosyne.migrate. Never edit
-- this file after it has been applied: add a new migration instead.
--
-- All three tables use B09's machinery: append-only by trigger for every role,
-- INSERT and SELECT only for chronos_app, a row_hash over every column except
-- seq and row_hash (so audit() re-checks them), and one journal line per insert
-- (written by chronos2.mnemosyne.ontology in the same transaction).
--
-- A trial row is its identity and never changes. What happens to it goes into
-- trial_event: `started` in the same transaction as the trial row (a deferred
-- constraint trigger refuses a trial committed without it), then at most one
-- terminal event (a partial unique index).

CREATE TYPE mnemosyne.trial_kind AS ENUM ('SEARCH', 'VERIFICATION');
CREATE TYPE mnemosyne.trial_state AS ENUM ('started', 'completed', 'pruned', 'errored', 'partial');

-- A hypothesis: written before any trial. grid is {axis: [values]} for a
-- search, NULL otherwise. hypothesis_id = content_hash({statement, prediction,
-- strategy_class, grid}).
CREATE TABLE mnemosyne.hypothesis (
    seq            bigserial UNIQUE NOT NULL,
    hypothesis_id  text PRIMARY KEY,
    statement      text NOT NULL,
    prediction     text NOT NULL,
    strategy_class text NOT NULL,
    grid           jsonb,
    registered_at  timestamptz NOT NULL,
    row_hash       text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.hypothesis');

-- A trial: one try, registered when it starts, before it has a result.
-- trial_key = content_hash of the try itself; trial_id = content_hash
-- ({hypothesis_id, trial_key}). The note is in neither.
CREATE TABLE mnemosyne.trial (
    seq              bigserial UNIQUE NOT NULL,
    trial_id         text PRIMARY KEY,
    trial_key        text NOT NULL,
    hypothesis_id    text NOT NULL REFERENCES mnemosyne.hypothesis (hypothesis_id),
    kind             mnemosyne.trial_kind NOT NULL,
    strategy_class   text NOT NULL,
    params           jsonb NOT NULL,
    dataset_hash     text NOT NULL,
    window_start     timestamptz NOT NULL,
    window_end       timestamptz NOT NULL,
    cost_config_hash text NOT NULL,
    seed             bigint NOT NULL,
    code_coordinate  jsonb NOT NULL,
    version_id       text NOT NULL,
    note             text,
    registered_at    timestamptz NOT NULL,
    row_hash         text NOT NULL,
    CHECK (window_start < window_end)
);
CREATE INDEX trial_trial_key ON mnemosyne.trial (trial_key);
CREATE INDEX trial_hypothesis_kind ON mnemosyne.trial (hypothesis_id, kind);
SELECT mnemosyne.make_append_only('mnemosyne.trial');

-- What happened to a trial: append-only events.
CREATE TABLE mnemosyne.trial_event (
    seq      bigserial PRIMARY KEY,
    trial_id text NOT NULL REFERENCES mnemosyne.trial (trial_id),
    state    mnemosyne.trial_state NOT NULL,
    at       timestamptz NOT NULL,
    row_hash text NOT NULL
);
CREATE UNIQUE INDEX trial_event_one_start
    ON mnemosyne.trial_event (trial_id) WHERE state = 'started';
CREATE UNIQUE INDEX trial_event_one_terminal
    ON mnemosyne.trial_event (trial_id) WHERE state <> 'started';
SELECT mnemosyne.make_append_only('mnemosyne.trial_event');

-- `started` in the same transaction as the trial row: checked at commit.
CREATE FUNCTION mnemosyne.require_started() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM mnemosyne.trial_event
        WHERE trial_id = NEW.trial_id AND state = 'started'
    ) THEN
        RAISE EXCEPTION 'trial % has no started event in the transaction that wrote it',
            NEW.trial_id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END
$$;
CREATE CONSTRAINT TRIGGER trial_written_with_started
    AFTER INSERT ON mnemosyne.trial
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.require_started();

GRANT SELECT, INSERT ON mnemosyne.hypothesis, mnemosyne.trial, mnemosyne.trial_event
    TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE
    mnemosyne.hypothesis_seq_seq, mnemosyne.trial_seq_seq, mnemosyne.trial_event_seq_seq
    TO chronos_app;

ALTER TYPE mnemosyne.trial_kind OWNER TO chronos_owner;
ALTER TYPE mnemosyne.trial_state OWNER TO chronos_owner;
ALTER TABLE mnemosyne.hypothesis OWNER TO chronos_owner;
ALTER TABLE mnemosyne.trial OWNER TO chronos_owner;
ALTER TABLE mnemosyne.trial_event OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.require_started() OWNER TO chronos_owner;
