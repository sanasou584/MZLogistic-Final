-- MZ Logistic - PostgreSQL
-- Systeme expert d'IA symbolique + OR-Tools.
-- Base.metadata.create_all() cree automatiquement ces tables sur une nouvelle base.
-- Ce fichier est fourni pour une creation manuelle ou une documentation SQL.

CREATE TABLE IF NOT EXISTS tournees (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(220) NOT NULL,
    execution_date DATE NOT NULL,
    start_hour INTEGER NOT NULL DEFAULT 8,
    depot_depart VARCHAR(80) NOT NULL,
    region VARCHAR(120) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'proposed',
    generated_by VARCHAR(80) NOT NULL DEFAULT 'symbolic_expert_ortools',
    courier_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE RESTRICT,
    distance_km DOUBLE PRECISION NOT NULL DEFAULT 0,
    total_weight_kg DOUBLE PRECISION NOT NULL DEFAULT 0,
    total_volume_m3 DOUBLE PRECISION NOT NULL DEFAULT 0,
    parcel_count INTEGER NOT NULL DEFAULT 0,
    heavy_parcel_count INTEGER NOT NULL DEFAULT 0,
    route_text TEXT,
    rejection_reason TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    accepted_at TIMESTAMP,
    rejected_at TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_tournees_execution_date ON tournees(execution_date);
CREATE INDEX IF NOT EXISTS ix_tournees_status ON tournees(status);
CREATE INDEX IF NOT EXISTS ix_tournees_depot_depart ON tournees(depot_depart);
CREATE INDEX IF NOT EXISTS ix_tournees_region ON tournees(region);

CREATE TABLE IF NOT EXISTS tournee_colis (
    id SERIAL PRIMARY KEY,
    tournee_id INTEGER NOT NULL REFERENCES tournees(id) ON DELETE CASCADE,
    colis_id INTEGER NOT NULL REFERENCES colis(id) ON DELETE RESTRICT,
    ordre INTEGER NOT NULL,
    distance_depuis_precedent DOUBLE PRECISION NOT NULL DEFAULT 0,
    CONSTRAINT uq_tournee_colis UNIQUE(tournee_id, colis_id)
);

CREATE INDEX IF NOT EXISTS ix_tournee_colis_tournee_id ON tournee_colis(tournee_id);
CREATE INDEX IF NOT EXISTS ix_tournee_colis_colis_id ON tournee_colis(colis_id);
