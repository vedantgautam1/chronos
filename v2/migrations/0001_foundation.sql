-- 0001_foundation (B09): Mnemosyne's schema, its two roles, the append-only
-- machinery and the journal. Applied once, in one transaction, by
-- chronos2.mnemosyne.migrate. Never edit this file after it has been applied:
-- the runner refuses to run if its bytes change. Add a new migration instead.

CREATE SCHEMA IF NOT EXISTS mnemosyne;

-- Roles belong to the whole Postgres server, not to one database, so a second
-- database on the same server finds them already there: create only if missing,
-- then (re)state the attributes, so a role made elsewhere can't arrive with
-- more power than this file gives it.
--   chronos_owner owns the objects.
--   chronos_app is what code connects as: INSERT and SELECT only, no DDL.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'chronos_owner') THEN
        CREATE ROLE chronos_owner;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'chronos_app') THEN
        CREATE ROLE chronos_app;
    END IF;
END
$$;
ALTER ROLE chronos_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
ALTER ROLE chronos_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

ALTER SCHEMA mnemosyne OWNER TO chronos_owner;
REVOKE ALL ON SCHEMA mnemosyne FROM PUBLIC;
GRANT USAGE ON SCHEMA mnemosyne TO chronos_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Append-only, for every role including the owner and a superuser: row
-- triggers refuse UPDATE and DELETE, a statement trigger refuses TRUNCATE.
-- Only switching the triggers off gets past them (owner or superuser), and
-- that is what the row hashes and mnemosyne audit() are for.
CREATE FUNCTION mnemosyne.refuse_change() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% on %.% refused: the table is append-only',
        TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
        USING ERRCODE = 'P0001';
END
$$;

CREATE FUNCTION mnemosyne.make_append_only(target regclass) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE format(
        'CREATE TRIGGER append_only_row BEFORE UPDATE OR DELETE ON %s '
        || 'FOR EACH ROW EXECUTE FUNCTION mnemosyne.refuse_change()',
        target);
    EXECUTE format(
        'CREATE TRIGGER append_only_truncate BEFORE TRUNCATE ON %s '
        || 'FOR EACH STATEMENT EXECUTE FUNCTION mnemosyne.refuse_change()',
        target);
END
$$;
REVOKE EXECUTE ON FUNCTION mnemosyne.make_append_only(regclass) FROM PUBLIC;

-- The journal: the audit trail. Every later table writes one line here per
-- insert. row_hash = content_hash({at, kind, subject, payload}), computed by
-- chronos2.mnemosyne.db.insert_journal and re-checked by audit().
CREATE TABLE mnemosyne.journal (
    seq      bigserial PRIMARY KEY,
    at       timestamptz NOT NULL,
    kind     text NOT NULL,
    subject  text NOT NULL,
    payload  jsonb NOT NULL,
    row_hash text NOT NULL
);
SELECT mnemosyne.make_append_only('mnemosyne.journal');
GRANT SELECT, INSERT ON mnemosyne.journal TO chronos_app;
GRANT USAGE, SELECT ON SEQUENCE mnemosyne.journal_seq_seq TO chronos_app;

ALTER TABLE mnemosyne.journal OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.refuse_change() OWNER TO chronos_owner;
ALTER FUNCTION mnemosyne.make_append_only(regclass) OWNER TO chronos_owner;
