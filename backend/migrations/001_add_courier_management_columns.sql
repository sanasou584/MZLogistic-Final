-- Migration manuelle optionnelle pour PostgreSQL.
-- Le backend applique aussi automatiquement ces colonnes au demarrage.

ALTER TABLE users ADD COLUMN IF NOT EXISTS assigned_region VARCHAR(120);
ALTER TABLE users ADD COLUMN IF NOT EXISTS assigned_depot VARCHAR(120);
ALTER TABLE users ADD COLUMN IF NOT EXISTS courier_status VARCHAR(30) NOT NULL DEFAULT 'active';
ALTER TABLE users ADD COLUMN IF NOT EXISTS day_off VARCHAR(20);
ALTER TABLE users ADD COLUMN IF NOT EXISTS contract_end_date DATE;
