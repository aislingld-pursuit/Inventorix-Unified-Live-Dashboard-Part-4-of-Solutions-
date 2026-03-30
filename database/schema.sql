-- ============================================================
--  NYC SHOWROOM  |  Unified Inventory DB Schema
--  Solution 04 - PostgreSQL (Supabase compatible)
-- ============================================================

-- USERS -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(60)  NOT NULL UNIQUE,
    display_name  VARCHAR(100) NOT NULL,
    password_hash TEXT         NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'coordinator',
    -- roles: 'admin', 'coordinator', 'viewer'
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    last_login    TIMESTAMPTZ
);

-- INVENTORY -------------------------------------------------------
CREATE TABLE IF NOT EXISTS inventory (
    id              SERIAL PRIMARY KEY,
    item_number     VARCHAR(20),
    sku             VARCHAR(60)  NOT NULL UNIQUE,
    collection      VARCHAR(100),
    gts_description TEXT,
    new_bin         VARCHAR(30),
    qty             INTEGER      NOT NULL DEFAULT 0,
    overflow_rack   BOOLEAN      NOT NULL DEFAULT FALSE,
    order_number    VARCHAR(60),
    notes           TEXT,
    low_stock_threshold INTEGER  NOT NULL DEFAULT 3,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Auto-update updated_at on every row change
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_inventory_updated ON inventory;
CREATE TRIGGER trg_inventory_updated
    BEFORE UPDATE ON inventory
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- TRANSACTIONS (audit log) ----------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    id              SERIAL PRIMARY KEY,
    inventory_id    INTEGER      REFERENCES inventory(id) ON DELETE SET NULL,
    sku             VARCHAR(60),
    gts_description TEXT,
    action          VARCHAR(20)  NOT NULL,  -- 'check_in', 'check_out', 'adjustment'
    qty_before      INTEGER,
    qty_change      INTEGER      NOT NULL,
    qty_after       INTEGER,
    performed_by    INTEGER      REFERENCES users(id) ON DELETE SET NULL,
    username        VARCHAR(60),
    reason          TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- INDEXES ---------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_inventory_sku        ON inventory(sku);
CREATE INDEX IF NOT EXISTS idx_inventory_collection ON inventory(collection);
CREATE INDEX IF NOT EXISTS idx_inventory_bin        ON inventory(new_bin);
CREATE INDEX IF NOT EXISTS idx_inventory_qty        ON inventory(qty);
CREATE INDEX IF NOT EXISTS idx_transactions_sku     ON transactions(sku);
CREATE INDEX IF NOT EXISTS idx_transactions_ts      ON transactions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_user    ON transactions(performed_by);
