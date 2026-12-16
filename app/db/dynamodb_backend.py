"""Amazon DynamoDB backend for BloodBridge using boto3."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

from app.db.base import BLOOD_GROUPS, DatabaseBackend, generate_id, utc_now_iso

PRIORITY_ORDER = {"Critical": 1, "Urgent": 2, "High": 3}


def _to_native(obj: Any) -> Any:
    """Convert DynamoDB Decimal values recursively into Python int/float."""
    if isinstance(obj, list):
        return [_to_native(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _to_native(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    return obj


class DynamoDBBackend(DatabaseBackend):
    """DynamoDB implementation of DatabaseBackend using IAM/environment credentials."""

    backend_name = "dynamodb"

    TABLE_SPECS = {
        "users": {"pk": "id", "gsi": ("email-index", "email")},
        "admin_accounts": {"pk": "id", "gsi": ("email-index", "email")},
        "donors": {"pk": "id", "gsi": None},
        "blood_requests": {"pk": "id", "gsi": None},
        "emergency_requests": {"pk": "id", "gsi": None},
        "blood_inventory": {"pk": "blood_group", "gsi": None},
    }

    def __init__(
        self,
        region_name: str,
        table_prefix: str = "bloodbridge_",
        endpoint_url: Optional[str] = None,
    ) -> None:
        self.region_name = region_name
        self.table_prefix = table_prefix
        self.endpoint_url = endpoint_url

        kwargs: Dict[str, Any] = {"region_name": region_name}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url

        # boto3 automatically resolves IAM role on EC2 or AWS_* environment variables.
        self.resource = boto3.resource("dynamodb", **kwargs)
        self.client = boto3.client("dynamodb", **kwargs)

    def _table_name(self, logical_name: str) -> str:
        return f"{self.table_prefix}{logical_name}"

    def _table(self, logical_name: str):
        return self.resource.Table(self._table_name(logical_name))

    def _scan_all(self, logical_name: str) -> List[Dict[str, Any]]:
        table = self._table(logical_name)
        items: List[Dict[str, Any]] = []
        resp = table.scan()
        items.extend(resp.get("Items", []))
        while "LastEvaluatedKey" in resp:
            resp = table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        return [_to_native(item) for item in items]

    def init_schema(self) -> None:
        existing = set(self.client.list_tables().get("TableNames", []))
        for logical_name, spec in self.TABLE_SPECS.items():
            tname = self._table_name(logical_name)
            if tname in existing:
                continue

            pk = spec["pk"]
            attr_defs = [{"AttributeName": pk, "AttributeType": "S"}]
            key_schema = [{"AttributeName": pk, "KeyType": "HASH"}]
            params: Dict[str, Any] = {
                "TableName": tname,
                "AttributeDefinitions": attr_defs,
                "KeySchema": key_schema,
                "BillingMode": "PAY_PER_REQUEST",
            }

            if spec["gsi"]:
                gsi_name, gsi_attr = spec["gsi"]
                attr_defs.append({"AttributeName": gsi_attr, "AttributeType": "S"})
                params["GlobalSecondaryIndexes"] = [
                    {
                        "IndexName": gsi_name,
                        "KeySchema": [{"AttributeName": gsi_attr, "KeyType": "HASH"}],
                        "Projection": {"ProjectionType": "ALL"},
                    }
                ]

            try:
                self.client.create_table(**params)
                waiter = self.client.get_waiter("table_exists")
                waiter.wait(TableName=tname)
            except ClientError as exc:
                if exc.response["Error"]["Code"] != "ResourceInUseException":
                    raise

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
        self._table("users").put_item(Item=record)
        return record

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        norm = email.strip().lower()
        table = self._table("users")
        try:
            resp = table.query(
                IndexName="email-index",
                KeyConditionExpression="email = :email",
                ExpressionAttributeValues={":email": norm},
            )
            items = resp.get("Items", [])
            return _to_native(items[0]) if items else None
        except ClientError:
            for item in self._scan_all("users"):
                if item.get("email", "").lower() == norm:
                    return item
            return None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        resp = self._table("users").get_item(Key={"id": user_id})
        item = resp.get("Item")
        return _to_native(item) if item else None

    def list_users(self) -> List[Dict[str, Any]]:
        items = self._scan_all("users")
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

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
        self._table("admin_accounts").put_item(Item=record)
        return record

    def get_admin_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        norm = email.strip().lower()
        table = self._table("admin_accounts")
        try:
            resp = table.query(
                IndexName="email-index",
                KeyConditionExpression="email = :email",
                ExpressionAttributeValues={":email": norm},
            )
            items = resp.get("Items", [])
            return _to_native(items[0]) if items else None
        except ClientError:
            for item in self._scan_all("admin_accounts"):
                if item.get("email", "").lower() == norm:
                    return item
            return None

    def get_admin_by_id(self, admin_id: str) -> Optional[Dict[str, Any]]:
        resp = self._table("admin_accounts").get_item(Key={"id": admin_id})
        item = resp.get("Item")
        return _to_native(item) if item else None

    def list_admins(self) -> List[Dict[str, Any]]:
        items = self._scan_all("admin_accounts")
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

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
            "consent_given": bool(data.get("consent_given", True)),
            "verified": bool(data.get("verified", True)),
            "created_at": data.get("created_at") or utc_now_iso(),
        }
        self._table("donors").put_item(Item=record)
        return record

    def get_donor(self, donor_id: str) -> Optional[Dict[str, Any]]:
        resp = self._table("donors").get_item(Key={"id": donor_id})
        item = resp.get("Item")
        return _to_native(item) if item else None

    def list_donors(
        self,
        blood_group: Optional[str] = None,
        location: Optional[str] = None,
        availability: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        items = self._scan_all("donors")
        if blood_group:
            bg = blood_group.strip().upper()
            items = [d for d in items if d.get("blood_group", "").upper() == bg]
        if location:
            loc = location.strip().lower()
            items = [
                d
                for d in items
                if loc in d.get("city", "").lower() or loc in d.get("area", "").lower()
            ]
        if availability:
            av = availability.strip().lower()
            items = [d for d in items if d.get("availability_status", "").lower() == av]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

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
        filtered = {k: v for k, v in updates.items() if k in allowed}
        if not filtered:
            return self.get_donor(donor_id)

        expr_parts = []
        expr_names = {}
        expr_vals = {}
        for idx, (key, val) in enumerate(filtered.items()):
            nk = f"#k{idx}"
            vk = f":v{idx}"
            expr_names[nk] = key
            expr_vals[vk] = val
            expr_parts.append(f"{nk} = {vk}")

        resp = self._table("donors").update_item(
            Key={"id": donor_id},
            UpdateExpression="SET " + ", ".join(expr_parts),
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_vals,
            ReturnValues="ALL_NEW",
        )
        return _to_native(resp.get("Attributes")) if resp.get("Attributes") else None

    def delete_donor(self, donor_id: str) -> bool:
        self._table("donors").delete_item(Key={"id": donor_id})
        return True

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
        self._table("blood_requests").put_item(Item=record)
        return record

    def get_blood_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        resp = self._table("blood_requests").get_item(Key={"id": request_id})
        item = resp.get("Item")
        return _to_native(item) if item else None

    def list_blood_requests(
        self,
        status: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        items = self._scan_all("blood_requests")
        if status:
            items = [r for r in items if r.get("status") == status]
        if user_id:
            items = [r for r in items if r.get("created_by_user_id") == user_id]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def update_blood_request_status(
        self,
        request_id: str,
        status: str,
        matched_donor_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        expr = "SET #st = :st, updated_at = :ua"
        names = {"#st": "status"}
        vals: Dict[str, Any] = {":st": status, ":ua": now}
        if matched_donor_id is not None:
            expr += ", donor_id = :di"
            vals[":di"] = matched_donor_id
        resp = self._table("blood_requests").update_item(
            Key={"id": request_id},
            UpdateExpression=expr,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=vals,
            ReturnValues="ALL_NEW",
        )
        return _to_native(resp.get("Attributes")) if resp.get("Attributes") else None

    def delete_blood_request(self, request_id: str) -> bool:
        self._table("blood_requests").delete_item(Key={"id": request_id})
        return True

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
        self._table("emergency_requests").put_item(Item=record)
        return record

    def get_emergency_request(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        resp = self._table("emergency_requests").get_item(Key={"id": emergency_id})
        item = resp.get("Item")
        return _to_native(item) if item else None

    def list_emergency_requests(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        items = self._scan_all("emergency_requests")
        if status:
            items = [e for e in items if e.get("status") == status]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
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

        expr_parts = []
        expr_names = {}
        expr_vals = {}
        for idx, (key, val) in enumerate(filtered.items()):
            nk = f"#k{idx}"
            vk = f":v{idx}"
            expr_names[nk] = key
            expr_vals[vk] = val
            expr_parts.append(f"{nk} = {vk}")

        resp = self._table("emergency_requests").update_item(
            Key={"id": emergency_id},
            UpdateExpression="SET " + ", ".join(expr_parts),
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_vals,
            ReturnValues="ALL_NEW",
        )
        return _to_native(resp.get("Attributes")) if resp.get("Attributes") else None

    def delete_emergency_request(self, emergency_id: str) -> bool:
        self._table("emergency_requests").delete_item(Key={"id": emergency_id})
        return True

    # --- Blood Inventory ---
    def list_inventory(self) -> List[Dict[str, Any]]:
        items = self._scan_all("blood_inventory")
        by_group = {i["blood_group"]: i for i in items}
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
        self._table("blood_inventory").put_item(Item=record)
        return record
