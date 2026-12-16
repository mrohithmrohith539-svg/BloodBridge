"""Local SQLite database backend for BloodBridge development and testing."""

from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

from app.db.base import BLOOD_GROUPS, DatabaseBackend, generate_id, utc_now_iso

PRIORITY_ORDER = {"Critical": 1, "Urgent": 2, "High": 3}


class SQLiteBackend(DatabaseBackend):
    """SQLite implementation of DatabaseBackend using Python's built-in sqlite3."""

    backend_name = "sqlite"

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    city TEXT DEFAULT '',
                    phone TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS admin_accounts (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'admin',
                    department TEXT DEFAULT 'Blood Bank Operations',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS donors (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    gender TEXT NOT NULL,
                    mobile TEXT NOT NULL,
                    email TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    city TEXT NOT NULL,
                    area TEXT NOT NULL,
                    last_donation_date TEXT DEFAULT '',
                    availability_status TEXT NOT NULL DEFAULT 'Available',
                    consent_given INTEGER NOT NULL DEFAULT 1,
                    verified INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS blood_requests (
                    id TEXT PRIMARY KEY,
                    requester_name TEXT NOT NULL,
                    patient_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    units_required INTEGER NOT NULL DEFAULT 1,
                    hospital_name TEXT NOT NULL,
                    city TEXT NOT NULL,
                    contact_number TEXT NOT NULL,
                    donor_id TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Pending',
                    notes TEXT DEFAULT '',
                    created_by_user_id TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS emergency_requests (
                    id TEXT PRIMARY KEY,
                    patient_name TEXT NOT NULL,
                    blood_group TEXT NOT NULL,
                    hospital_name TEXT NOT NULL,
                    location TEXT NOT NULL,
                    required_units INTEGER NOT NULL DEFAULT 1,
                    contact_number TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'Critical',
                    description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS blood_inventory (
                    blood_group TEXT PRIMARY KEY,
                    units_available INTEGER NOT NULL DEFAULT 0,
                    min_threshold INTEGER NOT NULL DEFAULT 5,
                    bank_location TEXT NOT NULL DEFAULT 'Central Blood Bank',
                    updated_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    # --- Users ---
    def create_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "id": data.get("id") or generate_id("usr"),
            "full_name": data["full_name"].strip(),
            "email": data["email"].strip().lower(),
            "password_hash": data["password_hash"],
            "role": data.get("role", "user"),
            "city": data.get("city", "").strip(),
            "phone": data.get("phone", "").strip(),
            "created_at": data.get("created_at") or utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, full_name, email, password_hash, role, city, phone, created_at)
                VALUES (:id, :full_name, :email, :password_hash, :role, :city, :phone, :created_at)
                """,
                record,
            )
            conn.commit()
        return record

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(email) = ?",
                (email.strip().lower(),),
            ).fetchone()
        return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def list_users(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Admin Accounts ---
    def create_admin(self, data: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "id": data.get("id") or generate_id("adm"),
            "full_name": data["full_name"].strip(),
            "email": data["email"].strip().lower(),
            "password_hash": data["password_hash"],
            "role": data.get("role", "admin"),
            "department": data.get("department", "Blood Bank Operations").strip(),
            "created_at": data.get("created_at") or utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO admin_accounts (id, full_name, email, password_hash, role, department, created_at)
                VALUES (:id, :full_name, :email, :password_hash, :role, :department, :created_at)
                """,
                record,
            )
            conn.commit()
        return record

    def get_admin_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM admin_accounts WHERE lower(email) = ?",
                (email.strip().lower(),),
            ).fetchone()
        return dict(row) if row else None

    def get_admin_by_id(self, admin_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM admin_accounts WHERE id = ?", (admin_id,)).fetchone()
        return dict(row) if row else None

    def list_admins(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM admin_accounts ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Donors ---
    def create_donor(self, data: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "id": data.get("id") or generate_id("dnr"),
            "full_name": data["full_name"].strip(),
            "age": int(data["age"]),
            "gender": data["gender"].strip(),
            "mobile": data["mobile"].strip(),
            "email": data["email"].strip().lower(),
            "blood_group": data["blood_group"].strip().upper(),
            "city": data["city"].strip(),
            "area": data["area"].strip(),
            "last_donation_date": (data.get("last_donation_date") or "").strip(),
            "availability_status": data.get("availability_status", "Available").strip(),
            "consent_given": 1 if data.get("consent_given", True) else 0,
            "verified": 1 if data.get("verified", True) else 0,
            "created_at": data.get("created_at") or utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO donors (
                    id, full_name, age, gender, mobile, email, blood_group,
                    city, area, last_donation_date, availability_status,
                    consent_given, verified, created_at
                )
                VALUES (
                    :id, :full_name, :age, :gender, :mobile, :email, :blood_group,
                    :city, :area, :last_donation_date, :availability_status,
                    :consent_given, :verified, :created_at
                )
                """,
                record,
            )
            conn.commit()
        record["consent_given"] = bool(record["consent_given"])
        record["verified"] = bool(record["verified"])
        return record

    def get_donor(self, donor_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM donors WHERE id = ?", (donor_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["consent_given"] = bool(item["consent_given"])
        item["verified"] = bool(item["verified"])
        return item

    def list_donors(
        self,
        blood_group: Optional[str] = None,
        location: Optional[str] = None,
        availability: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM donors WHERE 1=1"
        params: List[Any] = []
        if blood_group:
            query += " AND upper(blood_group) = ?"
            params.append(blood_group.strip().upper())
        if location:
            loc = f"%{location.strip().lower()}%"
            query += " AND (lower(city) LIKE ? OR lower(area) LIKE ?)"
            params.extend([loc, loc])
        if availability:
            query += " AND lower(availability_status) = ?"
            params.append(availability.strip().lower())
        query += " ORDER BY created_at DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        results = []
        for row in rows:
            item = dict(row)
            item["consent_given"] = bool(item["consent_given"])
            item["verified"] = bool(item["verified"])
            results.append(item)
        return results

    def update_donor(self, donor_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "full_name",
            "age",
            "gender",
            "mobile",
            "email",
            "blood_group",
            "city",
            "area",
            "last_donation_date",
            "availability_status",
            "verified",
        }
        filtered = {}
        for k, v in updates.items():
            if k in allowed:
                if k == "verified":
                    filtered[k] = 1 if v else 0
                else:
                    filtered[k] = v
        if not filtered:
            return self.get_donor(donor_id)

        assignments = ", ".join(f"{col} = :{col}" for col in filtered)
        filtered["donor_id"] = donor_id
        with self._connect() as conn:
            conn.execute(f"UPDATE donors SET {assignments} WHERE id = :donor_id", filtered)
            conn.commit()
        return self.get_donor(donor_id)

    def delete_donor(self, donor_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM donors WHERE id = ?", (donor_id,))
            conn.commit()
            return cur.rowcount > 0

    # --- Blood Requests ---
    def create_blood_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        record = {
            "id": data.get("id") or generate_id("req"),
            "requester_name": data["requester_name"].strip(),
            "patient_name": data["patient_name"].strip(),
            "blood_group": data["blood_group"].strip().upper(),
            "units_required": int(data.get("units_required", 1)),
            "hospital_name": data["hospital_name"].strip(),
            "city": data["city"].strip(),
            "contact_number": data["contact_number"].strip(),
            "donor_id": (data.get("donor_id") or "").strip(),
            "status": data.get("status", "Pending"),
            "notes": (data.get("notes") or "").strip(),
            "created_by_user_id": (data.get("created_by_user_id") or "").strip(),
            "created_at": data.get("created_at") or now,
            "updated_at": data.get("updated_at") or now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO blood_requests (
                    id, requester_name, patient_name, blood_group, units_required,
                    hospital_name, city, contact_number, donor_id, status, notes,
                    created_by_user_id, created_at, updated_at
                )
                VALUES (
                    :id, :requester_name, :patient_name, :blood_group, :units_required,
                    :hospital_name, :city, :contact_number, :donor_id, :status, :notes,
                    :created_by_user_id, :created_at, :updated_at
                )
                """,
                record,
            )
            conn.commit()
        return record

    def get_blood_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM blood_requests WHERE id = ?",
                (request_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_blood_requests(
        self,
        status: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM blood_requests WHERE 1=1"
        params: List[Any] = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if user_id:
            query += " AND created_by_user_id = ?"
            params.append(user_id)
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def update_blood_request_status(
        self,
        request_id: str,
        status: str,
        matched_donor_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        with self._connect() as conn:
            if matched_donor_id is not None:
                conn.execute(
                    "UPDATE blood_requests SET status = ?, donor_id = ?, updated_at = ? WHERE id = ?",
                    (status, matched_donor_id, now, request_id),
                )
            else:
                conn.execute(
                    "UPDATE blood_requests SET status = ?, updated_at = ? WHERE id = ?",
                    (status, now, request_id),
                )
            conn.commit()
        return self.get_blood_request(request_id)

    def delete_blood_request(self, request_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM blood_requests WHERE id = ?", (request_id,))
            conn.commit()
            return cur.rowcount > 0

    # --- Emergency Requests ---
    def create_emergency_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        record = {
            "id": data.get("id") or generate_id("emg"),
            "patient_name": data["patient_name"].strip(),
            "blood_group": data["blood_group"].strip().upper(),
            "hospital_name": data["hospital_name"].strip(),
            "location": data["location"].strip(),
            "required_units": int(data.get("required_units", 1)),
            "contact_number": data["contact_number"].strip(),
            "priority": data.get("priority", "Critical").strip(),
            "description": data["description"].strip(),
            "status": data.get("status", "Pending"),
            "created_at": data.get("created_at") or now,
            "updated_at": data.get("updated_at") or now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO emergency_requests (
                    id, patient_name, blood_group, hospital_name, location,
                    required_units, contact_number, priority, description,
                    status, created_at, updated_at
                )
                VALUES (
                    :id, :patient_name, :blood_group, :hospital_name, :location,
                    :required_units, :contact_number, :priority, :description,
                    :status, :created_at, :updated_at
                )
                """,
                record,
            )
            conn.commit()
        return record

    def get_emergency_request(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM emergency_requests WHERE id = ?",
                (emergency_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_emergency_requests(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM emergency_requests"
        params: List[Any] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        items = [dict(r) for r in rows]
        items.sort(
            key=lambda x: (
                0 if x.get("status") in ("Pending", "Matched") else 1,
                PRIORITY_ORDER.get(x.get("priority", "High"), 99),
            )
        )
        return items

    def update_emergency_request(
        self,
        emergency_id: str,
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        allowed = {"status", "priority", "required_units", "description"}
        filtered = {k: v for k, v in updates.items() if k in allowed}
        if not filtered:
            return self.get_emergency_request(emergency_id)
        filtered["updated_at"] = utc_now_iso()
        assignments = ", ".join(f"{col} = :{col}" for col in filtered)
        filtered["emergency_id"] = emergency_id
        with self._connect() as conn:
            conn.execute(
                f"UPDATE emergency_requests SET {assignments} WHERE id = :emergency_id",
                filtered,
            )
            conn.commit()
        return self.get_emergency_request(emergency_id)

    def delete_emergency_request(self, emergency_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM emergency_requests WHERE id = ?", (emergency_id,))
            conn.commit()
            return cur.rowcount > 0

    # --- Blood Inventory ---
    def list_inventory(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM blood_inventory").fetchall()
        by_group = {row["blood_group"]: dict(row) for row in rows}
        ordered = []
        for bg in BLOOD_GROUPS:
            if bg in by_group:
                ordered.append(by_group[bg])
            else:
                ordered.append(
                    {
                        "blood_group": bg,
                        "units_available": 0,
                        "min_threshold": 5,
                        "bank_location": "Central Blood Bank",
                        "updated_at": utc_now_iso(),
                    }
                )
        return ordered

    def upsert_inventory(
        self,
        blood_group: str,
        units_available: int,
        min_threshold: int = 5,
        bank_location: str = "Central Blood Bank",
    ) -> Dict[str, Any]:
        record = {
            "blood_group": blood_group.strip().upper(),
            "units_available": max(0, int(units_available)),
            "min_threshold": max(1, int(min_threshold)),
            "bank_location": bank_location.strip() or "Central Blood Bank",
            "updated_at": utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO blood_inventory (blood_group, units_available, min_threshold, bank_location, updated_at)
                VALUES (:blood_group, :units_available, :min_threshold, :bank_location, :updated_at)
                ON CONFLICT(blood_group) DO UPDATE SET
                    units_available = excluded.units_available,
                    min_threshold = excluded.min_threshold,
                    bank_location = excluded.bank_location,
                    updated_at = excluded.updated_at
                """,
                record,
            )
            conn.commit()
        return record
