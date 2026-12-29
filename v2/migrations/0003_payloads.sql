-- 0003_payloads (B11): what each trial produced -- its daily net returns, its
-- trades with every cost kept apart, and its data footprint (V2-D33, V2-D42).
-- Applied once, in one transaction, by chronos2.mnemosyne.migrate. Never edit
-- this file after it has been applied: add a new migration instead.
--
-- All three tables use B09's machinery: append-only by trigger for every role,
-- INSERT and SELECT only for chronos_app, a row_hash over every column except
-- seq and row_hash (audit() re-checks it), and one journal line per insert
-- (written by chronos2.mnemosyne.store in the same transaction). Every row is
-- keyed to a registered trial. Columns are types audit() can re-hash: the
-- calendar's step is whole microseconds (bigint), gaps are canonical JSON.

-- One row per trial: the calendar and the returns on it, and the total net
-- P&L of its trades.
CREATE TABLE mnemosyne.trial_returns (
    seq         bigserial UNIQUE NOT NULL,
    trial_id    text PRIMARY KEY REFERENCES mnemosyne.trial (trial_id),
    cal_start   timestamptz NOT NULL,
    cal_step_us bigint NOT NULL CHECK (cal_step_us > 0),
    cal_n       integer NOT NULL CHECK (cal_n > 0),
    net_returns float8[] NOT NULL,
    net_pnl     numeric NOT NULL,
    row_hash    text NOT NULL,
    CONSTRAINT trial_returns_length CHECK (
        array_ndims(net_returns) = 1 AND cardinality(net_returns) = cal_n
    )
);
SELECT mnemosyne.make_append_only('mnemosyne.trial_returns');

-- One row per trade, in the order the engine handed them over.
CREATE TABLE mnemosyne.trial_trade (
    seq            bigserial PRIMARY KEY,
    trial_id       text NOT NULL REFERENCES mnemosyne.trial (trial_id),
    ordinal        integer NOT NULL CHECK (ordinal >= 0),
    entry_at       timestamptz NOT NULL,
    exit_at        timestamptz NOT NULL,
    side           text NOT NULL CHECK (side IN ('long', 'short')),
    contracts      bigint NOT NULL CHECK (contracts > 0),
    entry_price    numeric NOT NULL,
    exit_price     numeric NOT NULL,
    gross_pnl      numeric NOT NULL,
    commission     numeric NOT NULL CHECK (commission >= 0),
    exchange_fee   numeric NOT NULL CHECK (exchange_fee >= 0),
    regulatory_fee numeric NOT NULL CHECK (regulatory_fee >= 0),
    spread         numeric NOT NULL CHECK (spread >= 0),
    slippage       numeric NOT NULL CHECK (slippage >= 0),
    funding        numeric NOT NULL,
    basis          numeric NOT NULL,
    net_pnl        numeric NOT NULL,
    row_hash       text NOT NULL,
    UNIQUE (trial_id, ordinal),
    CHECK (entry_at < exit_at),
    CONSTRAINT trial_trade_net_identity CHECK (
        net_pnl = gross_pnl - (commission + exchange_fee + regulatory_fee + spread
                               + slippage + funding + basis)
    )
);
SELECT mnemosyne.make_append_only('mnemosyne.trial_trade');

-- One row per trial: what it actually read.
CREATE TABLE mnemosyne.trial_footprint (
    seq                bigserial UNIQUE NOT NULL,
    trial_id           text PRIMARY KEY REFERENCES mnemosyne.trial (trial_id),
    assets             text[] NOT NULL CHECK (cardinality(assets) > 0),
    max_timestamp_read timestamptz NOT NULL,
    snapshot_hashes    text[] NOT NULL,
    code_coordinate    jsonb NOT NULL,
    partial            boolean NOT NULL,
    gaps               jsonb NOT NULL,
    series             text,
    row_hash           text NOT NULL,
    CONSTRAINT trial_footprint_partial_if_gaps CHECK (partial OR gaps = '[]'::jsonb)
);
SELECT mnemosyne.make_append_only('mnemosyne.trial_footprint');

-- One calendar per dataset and window: a second trial on the same dataset hash
-- and the same window must use the calendar the first one stored. The advisory
-- lock makes two sessions storing at once take turns.
CREATE INDEX trial_dataset_window ON mnemosyne.trial (dataset_hash, window_start, window_end);

CREATE FUNCTION mnemosyne.one_calendar() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    t mnemosyne.trial%ROWTYPE;
BEGIN
    SELECT * INTO t FROM mnemosyne.trial WHERE trial_id = NEW.trial_id;
    PERFORM pg_advisory_xact_lock(hashtextextended(
        t.dataset_hash || extract(epoch FROM t.window_start)::text
        || '/' || extract(epoch FROM t.window_end)::text, 11));
    IF EXISTS (
        SELECT FROM mnemosyne.trial_returns r JOIN mnemosyne.trial o USING (trial_id)
        WHERE o.dataset_hash = t.dataset_hash AND o.window_start = t.window_start
          AND o.window_end = t.window_end
          AND (r.cal_start, r.cal_step_us, r.cal_n)
              IS DISTINCT FROM (NEW.cal_start, NEW.cal_step_us, NEW.cal_n)
    ) THEN
        RAISE EXCEPTION 'trial %: dataset % on [%, %) already has another calendar',
            NEW.trial_id, t.dataset_hash, t.window_start, t.window_end
            USING ERRCODE = 'check_violation', CONSTRAINT = 'one_calendar_per_dataset_window';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER one_calendar BEFORE INSERT ON mnemosyne.trial_returns
    FOR EACH ROW EXECUTE FUNCTION mnemosyne.one_calendar();

GRANT SELECT, INSERT ON mnemosyne.trial_returns, mnemosyne.trial_trade, mnemosyne.trial_footprint
    TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE
    mnemosyne.trial_returns_seq_seq, mnemosyne.trial_trade_seq_seq,
    mnemosyne.trial_footprint_seq_seq
    TO chronos_app;

ALTER TABLE mnemosyne.trial_returns OWNER TO chronos_owner;
ALTER TABLE mnemosyne.trial_trade OWNER TO chronos_owner;
ALTER TABLE mnemosyne.trial_footprint OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.one_calendar() OWNER TO chronos_owner;
