from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


# Base.metadata.create_all() creates missing tables but does not add columns to an
# existing table. These lightweight migrations keep old local databases usable.
USER_COLUMN_MIGRATIONS = {
    "assigned_region": "VARCHAR(120)",
    "assigned_depot": "VARCHAR(120)",
    "courier_status": "VARCHAR(30) NOT NULL DEFAULT 'active'",
    "day_off": "VARCHAR(20)",
    "contract_end_date": "DATE",
}


def ensure_user_courier_columns(engine: Engine) -> None:
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("users")}
    missing = [name for name in USER_COLUMN_MIGRATIONS if name not in existing_columns]
    if not missing:
        return

    with engine.begin() as connection:
        for column_name in missing:
            definition = USER_COLUMN_MIGRATIONS[column_name]
            connection.execute(
                text(f"ALTER TABLE users ADD COLUMN {column_name} {definition}")
            )
