"""Input validation helpers for all BloodBridge forms and APIs."""

from datetime import date
import re
from typing import Any, Dict, List, Tuple

from app.db.base import (
    AVAILABILITY_STATUSES,
    BLOOD_GROUPS,
    EMERGENCY_PRIORITIES,
    REQUEST_STATUSES,
)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{10,16}$")


def _clean_phone_digits(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def validate_donor_form(form: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate donor registration input and return (cleaned_data, errors)."""
    errors: List[str] = []

    full_name = (form.get("full_name") or "").strip()
    age_raw = (form.get("age") or "").strip()
    gender = (form.get("gender") or "").strip()
    mobile = (form.get("mobile") or "").strip()
    email = (form.get("email") or "").strip().lower()
    blood_group = (form.get("blood_group") or "").strip().upper()
    city = (form.get("city") or "").strip()
    area = (form.get("area") or "").strip()
    last_donation_date = (form.get("last_donation_date") or "").strip()
    availability_status = (form.get("availability_status") or "Available").strip()
    consent = str(form.get("consent_given") or "").lower() in ("on", "true", "1", "yes")

    if len(full_name) < 2 or len(full_name) > 80:
        errors.append("Full name must be between 2 and 80 characters.")

    try:
        age = int(age_raw)
        if age < 18 or age > 65:
            errors.append("Donor age must be between 18 and 65 years.")
    except (ValueError, TypeError):
        age = 0
        errors.append("Please enter a valid numeric age (18–65).")

    if gender not in ("Male", "Female", "Other"):
        errors.append("Please select a valid gender.")

    digits = _clean_phone_digits(mobile)
    if not PHONE_REGEX.match(mobile) or len(digits) < 10 or len(digits) > 15:
        errors.append("Please enter a valid 10–15 digit mobile number.")

    if not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address.")

    if blood_group not in BLOOD_GROUPS:
        errors.append("Please select a valid blood group.")

    if len(city) < 2 or len(city) > 60:
        errors.append("City name must be between 2 and 60 characters.")

    if len(area) < 2 or len(area) > 80:
        errors.append("Area / Location must be between 2 and 80 characters.")

    if last_donation_date:
        try:
            parsed_date = date.fromisoformat(last_donation_date)
            if parsed_date > date.today():
                errors.append("Last donation date cannot be in the future.")
        except ValueError:
            errors.append("Last donation date must be a valid date (YYYY-MM-DD).")

    if availability_status not in AVAILABILITY_STATUSES:
        errors.append("Please select a valid availability status.")

    if not consent:
        errors.append("Please confirm privacy-protected connection consent to register.")

    cleaned = {
        "full_name": full_name,
        "age": age,
        "gender": gender,
        "mobile": mobile,
        "email": email,
        "blood_group": blood_group,
        "city": city,
        "area": area,
        "last_donation_date": last_donation_date,
        "availability_status": availability_status,
        "consent_given": consent,
    }
    return cleaned, errors


def validate_blood_request_form(form: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate standard blood request / donor connection request form."""
    errors: List[str] = []

    requester_name = (form.get("requester_name") or "").strip()
    patient_name = (form.get("patient_name") or "").strip()
    blood_group = (form.get("blood_group") or "").strip().upper()
    units_raw = (form.get("units_required") or "1").strip()
    hospital_name = (form.get("hospital_name") or "").strip()
    city = (form.get("city") or "").strip()
    contact_number = (form.get("contact_number") or "").strip()
    donor_id = (form.get("donor_id") or "").strip()
    notes = (form.get("notes") or "").strip()

    if len(requester_name) < 2:
        errors.append("Requester name must be at least 2 characters.")
    if len(patient_name) < 2:
        errors.append("Patient name must be at least 2 characters.")
    if blood_group not in BLOOD_GROUPS:
        errors.append("Please select a valid blood group.")

    try:
        units_required = int(units_raw)
        if units_required < 1 or units_required > 20:
            errors.append("Required units must be between 1 and 20.")
    except (ValueError, TypeError):
        units_required = 1
        errors.append("Please enter a valid number of units (1–20).")

    if len(hospital_name) < 2:
        errors.append("Hospital name is required.")
    if len(city) < 2:
        errors.append("City is required.")

    digits = _clean_phone_digits(contact_number)
    if not PHONE_REGEX.match(contact_number) or len(digits) < 10 or len(digits) > 15:
        errors.append("Please enter a valid 10–15 digit contact number.")

    cleaned = {
        "requester_name": requester_name,
        "patient_name": patient_name,
        "blood_group": blood_group,
        "units_required": units_required,
        "hospital_name": hospital_name,
        "city": city,
        "contact_number": contact_number,
        "donor_id": donor_id,
        "notes": notes,
    }
    return cleaned, errors


def validate_emergency_form(form: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate emergency blood request submission."""
    errors: List[str] = []

    patient_name = (form.get("patient_name") or "").strip()
    blood_group = (form.get("blood_group") or "").strip().upper()
    hospital_name = (form.get("hospital_name") or "").strip()
    location = (form.get("location") or "").strip()
    units_raw = (form.get("required_units") or "1").strip()
    contact_number = (form.get("contact_number") or "").strip()
    priority = (form.get("priority") or "Critical").strip()
    description = (form.get("description") or "").strip()

    if len(patient_name) < 2:
        errors.append("Patient name must be at least 2 characters.")
    if blood_group not in BLOOD_GROUPS:
        errors.append("Please select a valid required blood group.")
    if len(hospital_name) < 2:
        errors.append("Hospital name is required.")
    if len(location) < 2:
        errors.append("Location is required.")

    try:
        required_units = int(units_raw)
        if required_units < 1 or required_units > 20:
            errors.append("Required units must be between 1 and 20.")
    except (ValueError, TypeError):
        required_units = 1
        errors.append("Please enter a valid number of required units (1–20).")

    digits = _clean_phone_digits(contact_number)
    if not PHONE_REGEX.match(contact_number) or len(digits) < 10 or len(digits) > 15:
        errors.append("Please enter a valid 10–15 digit emergency contact number.")

    if priority not in EMERGENCY_PRIORITIES:
        errors.append("Please select a valid emergency priority level.")

    if len(description) < 10:
        errors.append("Please provide a brief emergency description (at least 10 characters).")

    cleaned = {
        "patient_name": patient_name,
        "blood_group": blood_group,
        "hospital_name": hospital_name,
        "location": location,
        "required_units": required_units,
        "contact_number": contact_number,
        "priority": priority,
        "description": description,
    }
    return cleaned, errors


def validate_signup_form(form: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate user account signup form."""
    errors: List[str] = []

    full_name = (form.get("full_name") or "").strip()
    email = (form.get("email") or "").strip().lower()
    password = form.get("password") or ""
    confirm_password = form.get("confirm_password") or ""
    city = (form.get("city") or "").strip()
    phone = (form.get("phone") or "").strip()

    if len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    if not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if password != confirm_password:
        errors.append("Passwords do not match.")
    if phone:
        digits = _clean_phone_digits(phone)
        if not PHONE_REGEX.match(phone) or len(digits) < 10:
            errors.append("Please enter a valid phone number.")

    cleaned = {
        "full_name": full_name,
        "email": email,
        "password": password,
        "city": city,
        "phone": phone,
    }
    return cleaned, errors


def validate_status_value(status: str) -> bool:
    return status in REQUEST_STATUSES
