"""Privacy protection helpers so personal contact details are never exposed publicly."""

from typing import Any, Dict


def mask_phone(phone: str) -> str:
    """Mask all but the last 4 digits of a phone number."""
    if not phone:
        return "Protected"
    cleaned = phone.strip()
    if len(cleaned) <= 4:
        return "****"
    visible = cleaned[-4:]
    prefix = "+91 " if cleaned.startswith("+91") else ""
    return f"{prefix}••••••{visible}"


def mask_email(email: str) -> str:
    """Mask the local part of an email address."""
    if not email or "@" not in email:
        return "Protected"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[:2] + "***"
    return f"{masked_local}@{domain}"


def sanitize_donor_public(donor: Dict[str, Any]) -> Dict[str, Any]:
    """Return a privacy-safe donor dictionary for public pages and dashboards."""
    name_parts = (donor.get("full_name") or "Donor").split()
    if len(name_parts) > 1:
        public_name = f"{name_parts[0]} {name_parts[-1][0]}."
    else:
        public_name = name_parts[0]

    return {
        "id": donor.get("id"),
        "display_name": public_name,
        "blood_group": donor.get("blood_group"),
        "city": donor.get("city"),
        "area": donor.get("area"),
        "availability_status": donor.get("availability_status", "Available"),
        "last_donation_date": donor.get("last_donation_date") or "Not specified",
        "masked_contact": mask_phone(donor.get("mobile", "")),
        "masked_email": mask_email(donor.get("email", "")),
        "verified": bool(donor.get("verified", True)),
        "consent_given": bool(donor.get("consent_given", True)),
        "created_at": donor.get("created_at", ""),
    }


def sanitize_request_public(req: Dict[str, Any]) -> Dict[str, Any]:
    """Return a privacy-safe blood/emergency request dictionary for public dashboards."""
    sanitized = dict(req)
    sanitized["masked_contact"] = mask_phone(req.get("contact_number", ""))
    sanitized.pop("contact_number", None)
    return sanitized
