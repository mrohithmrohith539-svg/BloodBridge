"""Provision BloodBridge DynamoDB tables and optionally seed initial demo data.

Usage:
    python scripts/init_dynamodb.py
"""

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.config import Config
from app.db.dynamodb_backend import DynamoDBBackend
from app.db.seed import seed_initial_data


def main() -> None:
    region = os.environ.get("AWS_REGION", Config.AWS_REGION)
    prefix = os.environ.get("DYNAMODB_TABLE_PREFIX", Config.DYNAMODB_TABLE_PREFIX)
    endpoint_url = os.environ.get("DYNAMODB_ENDPOINT_URL") or None

    print(f"Initializing DynamoDB tables in region='{region}', prefix='{prefix}'...")
    backend = DynamoDBBackend(
        region_name=region,
        table_prefix=prefix,
        endpoint_url=endpoint_url,
    )
    backend.init_schema()
    print("All 6 DynamoDB tables verified/created successfully.")

    if Config.SEED_SAMPLE_DATA:
        seed_initial_data(backend, Config)
        print("Sample demonstration data seeded where tables were empty.")


if __name__ == "__main__":
    main()
