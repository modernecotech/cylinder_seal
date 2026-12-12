-- Run with psql -X -v ON_ERROR_STOP=1 -f against an isolated test cluster.
-- Use a temporary table, no application tables and no persistent changes.
BEGIN;
SET LOCAL search_path = pg_temp;
CREATE TEMPORARY TABLE restricted_categories (
    category TEXT PRIMARY KEY,
    display_name TEXT,
    restricted_for TEXT DEFAULT 'all_transfers',
    max_allowed_tier SMALLINT DEFAULT 2,
    effective_from DATE DEFAULT DATE '2026-10-01',
    effective_until DATE,
    cbi_circular_ref TEXT DEFAULT 'CBI-2026-Q4-001',
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    is_active BOOLEAN DEFAULT TRUE
);

INSERT INTO restricted_categories (category, display_name)
VALUES ('food','Food & staples'), ('textiles','Textiles & apparel'),
       ('household_goods','Household goods'), ('custom','Other');
UPDATE restricted_categories SET notes = 'operator rule' WHERE category = 'textiles';
UPDATE restricted_categories SET updated_at = now() + INTERVAL '1 hour' WHERE category = 'food';

\ir ../../../migrations/20260727000001_ordinary_payments.sql

INSERT INTO restricted_categories (category) VALUES ('new');
INSERT INTO restricted_categories (category, is_active) VALUES ('explicit', TRUE);

DO $$
BEGIN
    IF (SELECT array_agg(category ORDER BY category) FROM restricted_categories WHERE is_active)
        IS DISTINCT FROM ARRAY['custom', 'explicit', 'food', 'textiles'] THEN
        RAISE EXCEPTION 'unexpected restriction activation';
    END IF;
    IF (SELECT notes FROM restricted_categories WHERE category = 'textiles')
        IS DISTINCT FROM 'operator rule' THEN
        RAISE EXCEPTION 'edited rule changed';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM restricted_categories WHERE category = 'household_goods'
         AND NOT is_active AND notes LIKE '%unverified%') THEN
        RAISE EXCEPTION 'historical example missing';
    END IF;
END $$;
ROLLBACK;
