"""Automated test suite for BloodBridge covering routes, validation, privacy, and RBAC."""

import secrets
import pytest

from app import create_app
from app.config import Config, TestConfig
from app.db.seed import seed_initial_data


@pytest.fixture()
def app(tmp_path):
    class TempTestConfig(TestConfig):
        SQLITE_DB_PATH = str(tmp_path / "test_bloodbridge.db")
        WTF_CSRF_ENABLED = False
        SEED_SAMPLE_DATA = False
        DEFAULT_ADMIN_EMAIL = "test-admin@bloodbridge.org"
        DEFAULT_ADMIN_PASSWORD = secrets.token_urlsafe(16)
        DEFAULT_USER_EMAIL = "test-user@bloodbridge.org"
        DEFAULT_USER_PASSWORD = secrets.token_urlsafe(16)

    flask_app = create_app(TempTestConfig)
    db = flask_app.extensions["bloodbridge_db"]
    seed_initial_data(db, TempTestConfig)
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_home_page_and_live_stats(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Donate Blood," in html
    assert "Save Lives." in html
    assert "Become a Donor" in html
    assert "Find Blood Donors" in html
    assert "O+" in html
    assert "AB-" in html
    assert "About BloodBridge" in html
    assert "Connecting Donors, Saving Lives." in html
    assert "To make blood donation easier, faster and more accessible to everyone." in html
    assert "Why Blood Donation Is Important" in html
    assert "Easy Donor Registration" in html
    assert "Blood Group Search" in html
    assert "Emergency Blood Support" in html


def test_about_page(client):
    resp = client.get("/about")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "About BloodBridge" in html
    assert "One Registration. One Connection. One More Life Saved." in html
    assert "Real-Time Database Telemetry" in html


def test_donor_registration_and_privacy_masking(client):
    resp = client.post(
        "/register-donor",
        data={
            "full_name": "Kavya Krishnan",
            "age": "25",
            "gender": "Female",
            "mobile": "+919876543210",
            "email": "kavya.secret@example.org",
            "blood_group": "O-",
            "city": "Mysuru",
            "area": "Vijayanagar",
            "last_donation_date": "2026-06-01",
            "availability_status": "Available",
            "consent_given": "on",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Kavya K." in html
    # Raw private mobile/email must NOT appear on public donor search
    assert "+919876543210" not in html
    assert "kavya.secret@example.org" not in html
    assert "••••••3210" in html


def test_donor_validation_rejects_underage(client):
    resp = client.post(
        "/register-donor",
        data={
            "full_name": "Young Person",
            "age": "16",
            "gender": "Male",
            "mobile": "9876543210",
            "email": "young@example.org",
            "blood_group": "A+",
            "city": "Bengaluru",
            "area": "HSR",
            "availability_status": "Available",
            "consent_given": "on",
        },
    )
    assert resp.status_code == 200
    assert "Donor age must be between 18 and 65 years." in resp.get_data(as_text=True)


def test_donor_search_filters(client):
    resp = client.get("/donors?blood_group=O%2B&location=Indiranagar")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Aarav K." in html
    assert "Priya N." not in html


def test_emergency_request_submission(client):
    resp = client.post(
        "/emergency",
        data={
            "patient_name": "Raghavendra Rao",
            "blood_group": "AB-",
            "hospital_name": "Narayana Health",
            "location": "Bommasandra, Bengaluru",
            "required_units": "2",
            "contact_number": "+919845998877",
            "priority": "Critical",
            "description": "Emergency cardiac surgery ICU standby units required immediately.",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Raghavendra Rao" in html
    assert "Narayana Health" in html
    assert "+919845998877" not in html


def test_user_signup_login_and_rbac_blocks_admin(client):
    # Sign up a regular user
    resp = client.post(
        "/signup",
        data={
            "full_name": "Test Citizen",
            "email": "citizen@example.org",
            "city": "Bengaluru",
            "phone": "+919988776655",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "BloodBridge User Dashboard" in resp.get_data(as_text=True)

    # Regular user must be forbidden from /admin
    admin_resp = client.get("/admin/")
    assert admin_resp.status_code == 403


def test_admin_login_and_inventory_and_status_updates(client, app):
    # Unauthenticated access redirects to admin login
    unauth = client.get("/admin/")
    assert unauth.status_code == 302
    assert "/admin/login" in unauth.headers["Location"]

    # Login as seeded admin
    login_resp = client.post(
        "/admin/login",
        data={
            "email": app.config["DEFAULT_ADMIN_EMAIL"],
            "password": app.config["DEFAULT_ADMIN_PASSWORD"],
        },
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert "Administrator Dashboard" in login_resp.get_data(as_text=True)

    # Update blood inventory for O-
    inv_resp = client.post(
        "/admin/inventory/update",
        data={
            "blood_group": "O-",
            "units_available": "14",
            "min_threshold": "5",
            "bank_location": "Central Emergency Vault",
        },
        follow_redirects=True,
    )
    assert inv_resp.status_code == 200
    assert "Updated O- blood inventory to 14 unit(s)." in inv_resp.get_data(as_text=True)

    # Logout clears session
    logout_resp = client.post("/logout", follow_redirects=True)
    assert logout_resp.status_code == 200
    assert "You have been logged out securely." in logout_resp.get_data(as_text=True)
    assert client.get("/admin/").status_code == 302


def test_api_health_and_stats(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    payload = stats.get_json()
    assert payload["total_donors"] >= 1
    assert "blood_group_stats" in payload


def test_sqlite_donor_registration_and_search_roundtrip(client, app):
    # Register a new donor in B- / Kochi
    reg_resp = client.post(
        "/register-donor",
        data={
            "full_name": "Arjun Menon",
            "age": "28",
            "gender": "Male",
            "mobile": "+919123456789",
            "email": "arjun.menon@example.org",
            "blood_group": "B-",
            "city": "Kochi",
            "area": "Edappally",
            "last_donation_date": "2026-05-15",
            "availability_status": "Available",
            "consent_given": "on",
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    assert "Arjun M." in reg_resp.get_data(as_text=True)

    # Search specifically for B- in Kochi
    search_resp = client.get("/donors?blood_group=B-&location=Kochi")
    assert search_resp.status_code == 200
    html = search_resp.get_data(as_text=True)
    assert "Arjun M." in html
    assert "Edappally, Kochi" in html
    assert "+919123456789" not in html


def test_no_exposed_credentials_on_login_pages(client):
    admin_login_html = client.get("/admin/login").get_data(as_text=True)
    user_login_html = client.get("/login").get_data(as_text=True)
    assert "Admin@BloodBridge2026" not in admin_login_html
    assert "User@BloodBridge2026" not in user_login_html
    assert Config.SECRET_KEY != "bloodbridge-dev-secret-change-in-production"
