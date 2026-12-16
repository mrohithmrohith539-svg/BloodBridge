"""Create a BloodBridge administrator account interactively or from environment variables.

Usage:
    python scripts/create_admin.py
"""

import getpass
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.db import get_db


def main() -> None:
    app = create_app()
    with app.app_context():
        db = get_db()
        full_name = input("Admin Full Name [Dr. Admin]: ").strip() or "Dr. Admin"
        email = input("Admin Email [admin@bloodbridge.org]: ").strip().lower() or "admin@bloodbridge.org"

        if db.get_admin_by_email(email):
            print(f"An admin account with email '{email}' already exists.")
            sys.exit(1)

        password = getpass.getpass("Admin Password (min 8 chars): ")
        if len(password) < 8:
            print("Error: Password must be at least 8 characters long.")
            sys.exit(1)

        confirm = getpass.getpass("Confirm Password: ")
        if password != confirm:
            print("Error: Passwords do not match.")
            sys.exit(1)

        created = db.create_admin(
            {
                "full_name": full_name,
                "email": email,
                "password_hash": generate_password_hash(password),
                "role": "admin",
                "department": "Blood Bank Operations",
            }
        )
        print(f"Administrator account created successfully: {created['email']} (id={created['id']})")


if __name__ == "__main__":
    main()
