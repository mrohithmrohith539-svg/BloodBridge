"""Application configuration for BloodBridge."""

import os
from pathlib import Path
import secrets
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central Flask and database configuration loaded from environment variables."""

    FLASK_ENV = os.environ.get("FLASK_ENV", "development").strip().lower()
    DEBUG = FLASK_ENV == "development"

    # Never hardcode a static secret key; read from environment or generate an ephemeral key.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SECRET_KEY_FROM_ENV = bool(os.environ.get("SECRET_KEY"))

    # Session security (secure cookies default ON in production HTTPS deployments like Render)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.environ.get(
            "SESSION_COOKIE_SECURE",
            "true" if FLASK_ENV == "production" else "false",
        ).lower()
        == "true"
    )

    # Database backend selection
    DB_BACKEND = os.environ.get("DB_BACKEND", "auto").strip().lower()
    USE_DYNAMODB = os.environ.get("USE_DYNAMODB", "false").strip().lower() == "true"
    SQLITE_DB_PATH = os.environ.get(
        "SQLITE_DB_PATH",
        str(BASE_DIR / "instance" / "bloodbridge.db"),
    )

    # AWS / DynamoDB configuration (credentials are resolved by boto3/IAM, never hardcoded)
    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    DYNAMODB_TABLE_PREFIX = os.environ.get("DYNAMODB_TABLE_PREFIX", "bloodbridge_")
    DYNAMODB_ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT_URL", "").strip() or None

    # Initial account seeding from environment variables only (no hardcoded passwords in Git)
    SEED_SAMPLE_DATA = os.environ.get("SEED_SAMPLE_DATA", "true").strip().lower() == "true"
    DEFAULT_ADMIN_EMAIL = os.environ.get("DEFAULT_ADMIN_EMAIL", "admin@bloodbridge.org")
    DEFAULT_ADMIN_PASSWORD = os.environ.get("DEFAULT_ADMIN_PASSWORD", "")
    DEFAULT_USER_EMAIL = os.environ.get("DEFAULT_USER_EMAIL", "user@bloodbridge.org")
    DEFAULT_USER_PASSWORD = os.environ.get("DEFAULT_USER_PASSWORD", "")

    @classmethod
    def resolved_db_backend(cls) -> str:
        """Resolve whether to use 'dynamodb' or 'sqlite'."""
        if cls.DB_BACKEND == "dynamodb":
            return "dynamodb"
        if cls.DB_BACKEND == "sqlite":
            return "sqlite"
        if cls.USE_DYNAMODB:
            return "dynamodb"
        return "sqlite"


class TestConfig(Config):
    """Configuration overrides for automated tests."""

    TESTING = True
    DEBUG = False
    DB_BACKEND = "sqlite"
    USE_DYNAMODB = False
    SEED_SAMPLE_DATA = False
    SESSION_COOKIE_SECURE = False
    SECRET_KEY = secrets.token_hex(32)
