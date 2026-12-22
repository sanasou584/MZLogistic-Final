CREATE TABLE IF NOT EXISTS courier_leave_requests (
    id SERIAL PRIMARY KEY,
    courier_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    description_conge TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    denial_reason TEXT NULL,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMPTZ NULL,
    reviewed_by_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_courier_leave_requests_courier_id
    ON courier_leave_requests(courier_id);
CREATE INDEX IF NOT EXISTS ix_courier_leave_requests_status
    ON courier_leave_requests(status);
CREATE INDEX IF NOT EXISTS ix_courier_leave_requests_start_date
    ON courier_leave_requests(start_date);
CREATE INDEX IF NOT EXISTS ix_courier_leave_requests_end_date
    ON courier_leave_requests(end_date);
