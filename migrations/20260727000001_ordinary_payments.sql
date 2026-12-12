-- Forward correction. 20260420000001 supplied three hypothetical examples.
-- 20260725000001 made all existing rows active when it added is_active.
-- Keep the original migration files and the stored reference for provenance.
-- Operators must opt in to activation on new inserts.
ALTER TABLE restricted_categories ALTER COLUMN is_active SET DEFAULT FALSE;

-- Match the entire original fixture, including its unchanged timestamps.
-- An edited label, note, window, source, scope, tier or update time disqualifies
-- a row. Never disable a rule just because it shares a category or reference.
UPDATE restricted_categories AS r
SET is_active = FALSE,
    notes = 'Illustrative historical example. CBI-2026-Q4-001 is unverified. See docs/payment-scenarios.md.',
    updated_at = CURRENT_TIMESTAMP
FROM (VALUES
    ('food', 'Food & staples'),
    ('textiles', 'Textiles & apparel'),
    ('household_goods', 'Household goods')
) AS seed(category, display_name)
WHERE r.category = seed.category
  AND r.display_name = seed.display_name
  AND r.restricted_for = 'all_transfers'
  AND r.max_allowed_tier = 2
  AND r.effective_from = DATE '2026-10-01'
  AND r.effective_until IS NULL
  AND r.cbi_circular_ref = 'CBI-2026-Q4-001'
  AND r.notes IS NULL
  AND r.created_at = r.updated_at
  AND r.is_active;
