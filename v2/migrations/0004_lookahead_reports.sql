-- 0004_lookahead_reports (B44): every look-ahead check's report, so the edge
-- check (B47) can refuse a candidate without a passing one. Applied once, in
-- one transaction, by chronos2.mnemosyne.migrate. Never edit this file after
-- it has been applied: add a new migration instead. Depends only on 0001.
--
-- B09's machinery: append-only by trigger for every role, INSERT and SELECT
-- only for chronos_app, a row_hash over every column except seq and row_hash
-- (audit() re-checks it), and one journal line per insert (written by
-- chronos2.lookahead.check in the same transaction).
--
-- A report is keyed by the strategy's name, the parameter point, a hash of the
-- strategy's source file, the lock-file hash, and the frame's snapshot hash
-- and window -- not the git commit, so an unrelated commit doesn't invalidate
-- every report (red team F19). A strategy may be checked more than once; each
-- check is a new row.

CREATE TABLE mnemosyne.lookahead_report (
    seq           bigserial PRIMARY KEY,
    strategy_name text NOT NULL CHECK (strategy_name <> ''),
    params        jsonb NOT NULL CHECK (jsonb_typeof(params) = 'object'),
    source_hash   text NOT NULL CHECK (source_hash ~ '^[0-9a-f]{64}$'),
    lock_hash     text NOT NULL CHECK (lock_hash ~ '^[0-9a-f]{64}$'),
    snapshot_hash text NOT NULL CHECK (snapshot_hash <> ''),
    window_start  timestamptz NOT NULL,
    window_end    timestamptz NOT NULL,
    seed          bigint NOT NULL,
    entries       integer NOT NULL CHECK (entries >= 0),
    result        text NOT NULL CHECK (result IN ('passed', 'failed', 'inconclusive')),
    failures      jsonb NOT NULL CHECK (jsonb_typeof(failures) = 'array'),
    checked_at    timestamptz NOT NULL,
    row_hash      text NOT NULL,
    CHECK (window_start < window_end),
    -- A pass lists no failure and rests on at least 30 entries in the window
    -- (red team F4); a failure lists at least one; inconclusive lists none.
    CONSTRAINT lookahead_report_passed CHECK (
        result <> 'passed' OR (failures = '[]'::jsonb AND entries >= 30)
    ),
    CONSTRAINT lookahead_report_failed CHECK (result <> 'failed' OR failures <> '[]'::jsonb),
    CONSTRAINT lookahead_report_inconclusive CHECK (
        result <> 'inconclusive' OR (failures = '[]'::jsonb AND entries < 30)
    )
);
SELECT mnemosyne.make_append_only('mnemosyne.lookahead_report');

CREATE INDEX lookahead_report_key ON mnemosyne.lookahead_report
    (strategy_name, source_hash, lock_hash, snapshot_hash, window_start, window_end);

GRANT SELECT, INSERT ON mnemosyne.lookahead_report TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE mnemosyne.lookahead_report_seq_seq TO chronos_app;

ALTER TABLE mnemosyne.lookahead_report OWNER TO chronos_owner;
