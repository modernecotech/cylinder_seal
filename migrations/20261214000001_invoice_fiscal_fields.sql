-- The business account migration creates invoices after the original optional extension.
ALTER TABLE invoices
    ADD COLUMN IF NOT EXISTS merchant_tax_id TEXT,
    ADD COLUMN IF NOT EXISTS withholding_pct NUMERIC(5,2) NOT NULL DEFAULT 0
        CHECK (withholding_pct >= 0 AND withholding_pct <= 100),
    ADD COLUMN IF NOT EXISTS fiscal_receipt_ref TEXT;  -- GTBD-issued receipt id, set after fiscalisation

CREATE INDEX IF NOT EXISTS idx_invoices_fiscal ON invoices (fiscal_receipt_ref)
    WHERE fiscal_receipt_ref IS NOT NULL;
