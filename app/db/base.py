"""Abstract database repository interface and shared constants for BloodBridge."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
AVAILABILITY_STATUSES = ["Available", "Busy", "Cooldown"]
REQUEST_STATUSES = ["Pending", "Matched", "Completed", "Cancelled"]
EMERGENCY_PRIORITIES = ["Critical", "Urgent", "High"]


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def generate_id(prefix: str = "") -> str:
    """Generate a compact unique string identifier."""
    token = uuid.uuid4().hex[:12]
    return f"{prefix}_{token}" if prefix else token


class DatabaseBackend(ABC):
    """Unified repository interface implemented by SQLite and DynamoDB backends."""

    backend_name: str = "base"

    @abstractmethod
    def init_schema(self) -> None:
        """Create tables or verify schema exists."""

    # --- Users ---
    @abstractmethod
    def create_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a new user record."""

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Fetch a user by normalized lowercase email."""

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a user by ID."""

    @abstractmethod
    def list_users(self) -> List[Dict[str, Any]]:
        """List all registered users."""

    # --- Admin Accounts ---
    @abstractmethod
    def create_admin(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a new admin account."""

    @abstractmethod
    def get_admin_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Fetch an admin account by normalized lowercase email."""

    @abstractmethod
    def get_admin_by_id(self, admin_id: str) -> Optional[Dict[str, Any]]:
        """Fetch an admin account by ID."""

    @abstractmethod
    def list_admins(self) -> List[Dict[str, Any]]:
        """List all admin accounts."""

    # --- Donors ---
    @abstractmethod
    def create_donor(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new donor."""

    @abstractmethod
    def get_donor(self, donor_id: str) -> Optional[Dict[str, Any]]:
        """Get a donor by ID."""

    @abstractmethod
    def list_donors(
        self,
        blood_group: Optional[str] = None,
        location: Optional[str] = None,
        availability: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search and list donors with optional filters."""

    @abstractmethod
    def update_donor(self, donor_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update donor fields such as availability or verification."""

    @abstractmethod
    def delete_donor(self, donor_id: str) -> bool:
        """Delete a donor record."""

    # --- Blood Requests ---
    @abstractmethod
    def create_blood_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a blood request."""

    @abstractmethod
    def get_blood_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a blood request by ID."""

    @abstractmethod
    def list_blood_requests(
        self,
        status: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """List blood requests sorted newest first."""

    @abstractmethod
    def update_blood_request_status(
        self,
        request_id: str,
        status: str,
        matched_donor_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update status of a blood request."""

    @abstractmethod
    def delete_blood_request(self, request_id: str) -> bool:
        """Delete a blood request."""

    # --- Emergency Requests ---
    @abstractmethod
    def create_emergency_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an emergency blood request."""

    @abstractmethod
    def get_emergency_request(self, emergency_id: str) -> Optional[Dict[str, Any]]:
        """Fetch an emergency request by ID."""

    @abstractmethod
    def list_emergency_requests(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List emergency requests ordered by priority and recency."""

    @abstractmethod
    def update_emergency_request(
        self,
        emergency_id: str,
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Update emergency request status or priority."""

    @abstractmethod
    def delete_emergency_request(self, emergency_id: str) -> bool:
        """Delete an emergency request."""

    # --- Blood Inventory ---
    @abstractmethod
    def list_inventory(self) -> List[Dict[str, Any]]:
        """Return inventory records for all 8 blood groups."""

    @abstractmethod
    def upsert_inventory(
        self,
        blood_group: str,
        units_available: int,
        min_threshold: int = 5,
        bank_location: str = "Central Blood Bank",
    ) -> Dict[str, Any]:
        """Create or update blood inventory stock for a blood group."""

    # --- Live Aggregated Statistics ---
    def get_platform_stats(self) -> Dict[str, Any]:
        """Compute live platform metrics directly from stored records."""
        donors = self.list_donors()
        blood_requests = self.list_blood_requests()
        emergencies = self.list_emergency_requests()
        inventory = self.list_inventory()

        inventory_map = {item["blood_group"]: item for item in inventory}
        blood_group_stats: Dict[str, Dict[str, Any]] = {}

        for bg in BLOOD_GROUPS:
            bg_donors = [d for d in donors if d.get("blood_group") == bg]
            bg_available = [d for d in bg_donors if d.get("availability_status") == "Available"]
            inv_item = inventory_map.get(bg, {})
            units = int(inv_item.get("units_available", 0))
            threshold = int(inv_item.get("min_threshold", 5))
            req_count = sum(1 for r in blood_requests if r.get("blood_group") == bg) + sum(
                1 for e in emergencies if e.get("blood_group") == bg
            )

            if units == 0 and len(bg_available) == 0:
                status_label = "Critical"
            elif units < threshold:
                status_label = "Low"
            elif units < threshold * 2:
                status_label = "Moderate"
            else:
                status_label = "Healthy"

            blood_group_stats[bg] = {
                "blood_group": bg,
                "donors_total": len(bg_donors),
                "donors_available": len(bg_available),
                "inventory_units": units,
                "min_threshold": threshold,
                "requests_count": req_count,
                "status_label": status_label,
                "bank_location": inv_item.get("bank_location", "Central Blood Bank"),
            }

        request_status_counts = {status: 0 for status in REQUEST_STATUSES}
        for req in blood_requests:
            st = req.get("status", "Pending")
            request_status_counts[st] = request_status_counts.get(st, 0) + 1

        emergency_status_counts = {status: 0 for status in REQUEST_STATUSES}
        for em in emergencies:
            st = em.get("status", "Pending")
            emergency_status_counts[st] = emergency_status_counts.get(st, 0) + 1

        successful_connections = (
            request_status_counts.get("Matched", 0)
            + request_status_counts.get("Completed", 0)
            + emergency_status_counts.get("Matched", 0)
            + emergency_status_counts.get("Completed", 0)
        )

        active_emergencies = sum(
            1 for em in emergencies if em.get("status") in ("Pending", "Matched")
        )

        return {
            "total_donors": len(donors),
            "available_donors": sum(
                1 for d in donors if d.get("availability_status") == "Available"
            ),
            "blood_requests_count": len(blood_requests),
            "emergency_requests_count": len(emergencies),
            "active_emergency_count": active_emergencies,
            "successful_connections": successful_connections,
            "total_inventory_units": sum(int(i.get("units_available", 0)) for i in inventory),
            "blood_group_stats": blood_group_stats,
            "request_status_counts": request_status_counts,
            "emergency_status_counts": emergency_status_counts,
        }
