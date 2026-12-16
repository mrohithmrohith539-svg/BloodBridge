"""Database factory returning the configured SQLite or DynamoDB backend."""

from flask import Flask, current_app

from app.config import Config
from app.db.base import DatabaseBackend
from app.db.dynamodb_backend import DynamoDBBackend
from app.db.seed import seed_initial_data
from app.db.sqlite_backend import SQLiteBackend


def create_db_backend(app: Flask) -> DatabaseBackend:
    """Instantiate, initialize, and optionally seed the active database backend."""
    backend_choice = app.config.get("DB_BACKEND", "auto").strip().lower()
    use_dynamo = app.config.get("USE_DYNAMODB", False)

    if backend_choice == "dynamodb" or (backend_choice == "auto" and use_dynamo):
        backend: DatabaseBackend = DynamoDBBackend(
            region_name=app.config["AWS_REGION"],
            table_prefix=app.config["DYNAMODB_TABLE_PREFIX"],
            endpoint_url=app.config.get("DYNAMODB_ENDPOINT_URL"),
        )
    else:
        backend = SQLiteBackend(db_path=app.config["SQLITE_DB_PATH"])

    backend.init_schema()
    if app.config.get("SEED_SAMPLE_DATA", True):
        seed_initial_data(backend, Config)
    return backend


def get_db() -> DatabaseBackend:
    """Return the active DatabaseBackend attached to the current Flask app."""
    return current_app.extensions["bloodbridge_db"]
