"""Sample demonstration data seeder for BloodBridge."""

from typing import Any
from werkzeug.security import generate_password_hash

from app.config import Config
from app.db.base import DatabaseBackend


def _cfg(config: Any, key: str, default: Any = "") -> Any:
    if isinstance(config, dict):
        return config.get(key, default)
    return getattr(config, key, default)


def seed_initial_data(db: DatabaseBackend, config: Any = Config) -> None:
    """Populate realistic sample records when the database is empty."""
    # Seed admin account only when DEFAULT_ADMIN_PASSWORD is explicitly configured via env
    admin_password = (_cfg(config, "DEFAULT_ADMIN_PASSWORD", "") or "").strip()
    admin_email = (_cfg(config, "DEFAULT_ADMIN_EMAIL", "admin@bloodbridge.org") or "").strip().lower()
    if not db.list_admins() and admin_password and admin_email:
        db.create_admin(
            {
                "full_name": "Dr. Ananya Sharma",
                "email": admin_email,
                "password_hash": generate_password_hash(admin_password),
                "role": "admin",
                "department": "Chief Medical Blood Bank Operations",
            }
        )

    # Seed sample user account only when DEFAULT_USER_PASSWORD is explicitly configured via env
    user_password = (_cfg(config, "DEFAULT_USER_PASSWORD", "") or "").strip()
    user_email = (_cfg(config, "DEFAULT_USER_EMAIL", "user@bloodbridge.org") or "").strip().lower()
    if not db.list_users() and user_password and user_email:
        db.create_user(
            {
                "full_name": "Rahul Verma",
                "email": user_email,
                "password_hash": generate_password_hash(user_password),
                "role": "user",
                "city": "Bengaluru",
                "phone": "+919000000000",
            }
        )

    # Seed blood inventory if all blood groups are zero/uninitialized
    existing_inventory = db.list_inventory()
    if all(int(item.get("units_available", 0)) == 0 for item in existing_inventory):
        initial_stock = [
            ("A+", 18, 6, "Central Blood Bank - Block A"),
            ("A-", 6, 4, "Central Blood Bank - Block A"),
            ("B+", 22, 6, "Metro Trauma Blood Center"),
            ("B-", 4, 5, "Metro Trauma Blood Center"),
            ("AB+", 10, 4, "Apex Regional Blood Hub"),
            ("AB-", 3, 4, "Apex Regional Blood Hub"),
            ("O+", 25, 8, "Central Blood Bank - Block B"),
            ("O-", 5, 6, "Emergency Universal Reserve"),
        ]
        for bg, units, threshold, loc in initial_stock:
            db.upsert_inventory(bg, units, threshold, loc)

    # Seed donors if empty
    if not db.list_donors():
        sample_donors = [
            {
                "full_name": "Aarav Kulkarni",
                "age": 26,
                "gender": "Male",
                "mobile": "+919845123401",
                "email": "aarav.k@example.org",
                "blood_group": "O+",
                "city": "Bengaluru",
                "area": "Indiranagar",
                "last_donation_date": "2026-07-14",
                "availability_status": "Available",
            },
            {
                "full_name": "Priya Nair",
                "age": 29,
                "gender": "Female",
                "mobile": "+919845123402",
                "email": "priya.nair@example.org",
                "blood_group": "A+",
                "city": "Bengaluru",
                "area": "Koramangala",
                "last_donation_date": "2026-06-20",
                "availability_status": "Available",
            },
            {
                "full_name": "Vikramaditya Rao",
                "age": 34,
                "gender": "Male",
                "mobile": "+919845123403",
                "email": "vikram.rao@example.org",
                "blood_group": "O-",
                "city": "Hyderabad",
                "area": "Madhapur",
                "last_donation_date": "2026-05-10",
                "availability_status": "Available",
            },
            {
                "full_name": "Sneha Deshmukh",
                "age": 24,
                "gender": "Female",
                "mobile": "+919845123404",
                "email": "sneha.d@example.org",
                "blood_group": "B+",
                "city": "Pune",
                "area": "Kothrud",
                "last_donation_date": "2026-08-02",
                "availability_status": "Available",
            },
            {
                "full_name": "Karthik Subramanian",
                "age": 31,
                "gender": "Male",
                "mobile": "+919845123405",
                "email": "karthik.s@example.org",
                "blood_group": "AB+",
                "city": "Chennai",
                "area": "Adyar",
                "last_donation_date": "2026-10-18",
                "availability_status": "Cooldown",
            },
            {
                "full_name": "Meera Joshi",
                "age": 27,
                "gender": "Female",
                "mobile": "+919845123406",
                "email": "meera.j@example.org",
                "blood_group": "A-",
                "city": "Mumbai",
                "area": "Bandra West",
                "last_donation_date": "2026-04-28",
                "availability_status": "Available",
            },
            {
                "full_name": "Rohan Malhotra",
                "age": 36,
                "gender": "Male",
                "mobile": "+919845123407",
                "email": "rohan.m@example.org",
                "blood_group": "B-",
                "city": "Delhi",
                "area": "Saket",
                "last_donation_date": "2026-07-05",
                "availability_status": "Available",
            },
            {
                "full_name": "Divya Menon",
                "age": 23,
                "gender": "Female",
                "mobile": "+919845123408",
                "email": "divya.m@example.org",
                "blood_group": "AB-",
                "city": "Bengaluru",
                "area": "Whitefield",
                "last_donation_date": "2026-06-12",
                "availability_status": "Available",
            },
            {
                "full_name": "Siddharth Patel",
                "age": 30,
                "gender": "Male",
                "mobile": "+919845123409",
                "email": "siddharth.p@example.org",
                "blood_group": "O+",
                "city": "Ahmedabad",
                "area": "Navrangpura",
                "last_donation_date": "2026-09-01",
                "availability_status": "Busy",
            },
            {
                "full_name": "Neha Chatterjee",
                "age": 28,
                "gender": "Female",
                "mobile": "+919845123410",
                "email": "neha.c@example.org",
                "blood_group": "B+",
                "city": "Bengaluru",
                "area": "Jayanagar",
                "last_donation_date": "2026-05-22",
                "availability_status": "Available",
            },
        ]
        for donor in sample_donors:
            db.create_donor(donor)

    # Seed regular blood requests if empty
    if not db.list_blood_requests():
        sample_requests = [
            {
                "requester_name": "Dr. Kavita Iyer",
                "patient_name": "Suresh Babu",
                "blood_group": "O+",
                "units_required": 2,
                "hospital_name": "Manipal Hospital",
                "city": "Bengaluru",
                "contact_number": "+919900112201",
                "status": "Completed",
                "notes": "Scheduled orthopedic surgery replacement units.",
            },
            {
                "requester_name": "Anil Kapoor",
                "patient_name": "Geeta Kapoor",
                "blood_group": "A+",
                "units_required": 1,
                "hospital_name": "Apollo Spectra Hospital",
                "city": "Bengaluru",
                "contact_number": "+919900112202",
                "status": "Matched",
                "notes": "Thalassemia regular transfusion support.",
            },
            {
                "requester_name": "Farhan Khan",
                "patient_name": "Imran Khan",
                "blood_group": "B-",
                "units_required": 2,
                "hospital_name": "Max Super Speciality Hospital",
                "city": "Delhi",
                "contact_number": "+919900112203",
                "status": "Pending",
                "notes": "Pre-operative standby requirement.",
            },
            {
                "requester_name": "Lakshmi Narayanan",
                "patient_name": "Ramesh Narayanan",
                "blood_group": "AB+",
                "units_required": 1,
                "hospital_name": "Fortis Malar Hospital",
                "city": "Chennai",
                "contact_number": "+919900112204",
                "status": "Completed",
                "notes": "Cardiology ward platelet and PRBC support.",
            },
        ]
        for req in sample_requests:
            db.create_blood_request(req)

    # Seed emergency requests if empty
    if not db.list_emergency_requests():
        sample_emergencies = [
            {
                "patient_name": "Arjun Mehta",
                "blood_group": "O-",
                "hospital_name": "St. John's Medical College Hospital",
                "location": "Koramangala, Bengaluru",
                "required_units": 3,
                "contact_number": "+919880001122",
                "priority": "Critical",
                "description": "Road traffic trauma ICU admission requiring immediate universal negative units.",
                "status": "Pending",
            },
            {
                "patient_name": "Pooja Sharma",
                "blood_group": "AB-",
                "hospital_name": "Aster CMI Hospital",
                "location": "Hebbal, Bengaluru",
                "required_units": 2,
                "contact_number": "+919880003344",
                "priority": "Urgent",
                "description": "Post-partum hemorrhage stabilization in maternity ICU.",
                "status": "Matched",
            },
            {
                "patient_name": "Mahesh Reddy",
                "blood_group": "B+",
                "hospital_name": "KIMS Hospital",
                "location": "Secunderabad, Hyderabad",
                "required_units": 2,
                "contact_number": "+919880005566",
                "priority": "High",
                "description": "Emergency gastrointestinal surgery requiring packed red cells.",
                "status": "Completed",
            },
        ]
        for em in sample_emergencies:
            db.create_emergency_request(em)
