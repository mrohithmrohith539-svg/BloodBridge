"""Public routes: Home, Donor Registration, Find Donors, Blood Request, Emergency."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.db import get_db
from app.db.base import AVAILABILITY_STATUSES, BLOOD_GROUPS, EMERGENCY_PRIORITIES
from app.utils.auth_helpers import get_current_session_user
from app.utils.privacy import sanitize_donor_public, sanitize_request_public
from app.utils.validators import (
    validate_blood_request_form,
    validate_donor_form,
    validate_emergency_form,
)

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def home():
    db = get_db()
    stats = db.get_platform_stats()
    active_emergencies = [
        sanitize_request_public(e)
        for e in db.list_emergency_requests()
        if e.get("status") in ("Pending", "Matched")
    ][:3]
    return render_template(
        "index.html",
        stats=stats,
        blood_groups=BLOOD_GROUPS,
        active_emergencies=active_emergencies,
    )


@public_bp.route("/about")
def about():
    db = get_db()
    stats = db.get_platform_stats()
    return render_template(
        "about.html",
        stats=stats,
        blood_groups=BLOOD_GROUPS,
    )


@public_bp.route("/register-donor", methods=["GET", "POST"])
def register_donor():
    form_data = {}
    if request.method == "POST":
        form_data = request.form.to_dict()
        cleaned, errors = validate_donor_form(form_data)
        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            db = get_db()
            created = db.create_donor(cleaned)
            flash(
                f"Thank you, {created['full_name']}! Your {created['blood_group']} donor profile has been registered with privacy protection.",
                "success",
            )
            return redirect(url_for("public.donors", blood_group=created["blood_group"]))

    return render_template(
        "register_donor.html",
        blood_groups=BLOOD_GROUPS,
        availability_statuses=AVAILABILITY_STATUSES,
        form_data=form_data,
    )


@public_bp.route("/donors")
def donors():
    db = get_db()
    blood_group = (request.args.get("blood_group") or "").strip().upper()
    location = (request.args.get("location") or "").strip()
    availability = (request.args.get("availability") or "").strip()

    if blood_group and blood_group not in BLOOD_GROUPS:
        blood_group = ""

    raw_donors = db.list_donors(
        blood_group=blood_group or None,
        location=location or None,
        availability=availability or None,
    )
    public_donors = [sanitize_donor_public(d) for d in raw_donors]

    return render_template(
        "donors.html",
        donors=public_donors,
        blood_groups=BLOOD_GROUPS,
        availability_statuses=AVAILABILITY_STATUSES,
        selected_blood_group=blood_group,
        search_location=location,
        selected_availability=availability,
    )


@public_bp.route("/request-blood", methods=["GET", "POST"])
def request_blood():
    form_data = {
        "blood_group": request.args.get("blood_group", ""),
        "donor_id": request.args.get("donor_id", ""),
    }
    if request.method == "POST":
        form_data = request.form.to_dict()
        cleaned, errors = validate_blood_request_form(form_data)
        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            db = get_db()
            current_user = get_current_session_user()
            if current_user:
                cleaned["created_by_user_id"] = current_user["id"]
            if cleaned.get("donor_id"):
                donor = db.get_donor(cleaned["donor_id"])
                if not donor:
                    cleaned["donor_id"] = ""
            created = db.create_blood_request(cleaned)
            flash(
                f"Blood request #{created['id']} for {created['blood_group']} ({created['units_required']} unit(s)) has been submitted. Our coordination team will notify matching donors safely.",
                "success",
            )
            return redirect(url_for("dashboard.user_dashboard"))

    return render_template(
        "request_blood.html",
        blood_groups=BLOOD_GROUPS,
        form_data=form_data,
    )


@public_bp.route("/emergency", methods=["GET", "POST"])
def emergency():
    db = get_db()
    form_data = {}
    if request.method == "POST":
        form_data = request.form.to_dict()
        cleaned, errors = validate_emergency_form(form_data)
        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            created = db.create_emergency_request(cleaned)
            flash(
                f"Emergency request #{created['id']} ({created['priority']} • {created['blood_group']}) has been logged and prioritized.",
                "success",
            )
            return redirect(url_for("public.emergency"))

    emergencies = [sanitize_request_public(e) for e in db.list_emergency_requests()]
    stats = db.get_platform_stats()

    return render_template(
        "emergency.html",
        blood_groups=BLOOD_GROUPS,
        priorities=EMERGENCY_PRIORITIES,
        emergencies=emergencies,
        stats=stats,
        form_data=form_data,
    )
