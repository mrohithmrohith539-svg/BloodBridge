"""Administrator Portal routes protected by strict Role-Based Access Control."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.db import get_db
from app.db.base import (
    AVAILABILITY_STATUSES,
    BLOOD_GROUPS,
    EMERGENCY_PRIORITIES,
    REQUEST_STATUSES,
)
from app.utils.auth_helpers import admin_required
from app.utils.validators import validate_status_value

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("")
@admin_bp.route("/")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = db.get_platform_stats()
    donors = db.list_donors()
    blood_requests = db.list_blood_requests()
    emergencies = db.list_emergency_requests()
    inventory = db.list_inventory()
    users = db.list_users()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        donors=donors,
        blood_requests=blood_requests,
        emergencies=emergencies,
        inventory=inventory,
        users_count=len(users),
        blood_groups=BLOOD_GROUPS,
        availability_statuses=AVAILABILITY_STATUSES,
        request_statuses=REQUEST_STATUSES,
        emergency_priorities=EMERGENCY_PRIORITIES,
    )


@admin_bp.route("/donors/<donor_id>/update", methods=["POST"])
@admin_required
def update_donor(donor_id: str):
    db = get_db()
    donor = db.get_donor(donor_id)
    if not donor:
        flash("Donor record not found.", "danger")
        return redirect(url_for("admin.admin_dashboard"))

    availability = (request.form.get("availability_status") or "").strip()
    verified = request.form.get("verified") == "true"
    updates = {"verified": verified}
    if availability in AVAILABILITY_STATUSES:
        updates["availability_status"] = availability

    db.update_donor(donor_id, updates)
    flash(f"Updated donor profile for {donor['full_name']}.", "success")
    return redirect(url_for("admin.admin_dashboard") + "#donors-panel")


@admin_bp.route("/donors/<donor_id>/delete", methods=["POST"])
@admin_required
def delete_donor(donor_id: str):
    db = get_db()
    if db.delete_donor(donor_id):
        flash("Donor record deleted.", "info")
    else:
        flash("Donor record not found.", "warning")
    return redirect(url_for("admin.admin_dashboard") + "#donors-panel")


@admin_bp.route("/requests/<request_id>/status", methods=["POST"])
@admin_required
def update_request_status(request_id: str):
    db = get_db()
    status = (request.form.get("status") or "").strip()
    donor_id = (request.form.get("donor_id") or "").strip() or None

    if not validate_status_value(status):
        flash("Invalid request status selected.", "danger")
        return redirect(url_for("admin.admin_dashboard") + "#requests-panel")

    updated = db.update_blood_request_status(request_id, status, matched_donor_id=donor_id)
    if not updated:
        flash("Blood request not found.", "danger")
    else:
        flash(f"Blood request #{request_id} updated to {status}.", "success")
    return redirect(url_for("admin.admin_dashboard") + "#requests-panel")


@admin_bp.route("/requests/<request_id>/delete", methods=["POST"])
@admin_required
def delete_request(request_id: str):
    db = get_db()
    if db.delete_blood_request(request_id):
        flash("Blood request removed.", "info")
    else:
        flash("Blood request not found.", "warning")
    return redirect(url_for("admin.admin_dashboard") + "#requests-panel")


@admin_bp.route("/emergencies/<emergency_id>/update", methods=["POST"])
@admin_required
def update_emergency(emergency_id: str):
    db = get_db()
    status = (request.form.get("status") or "").strip()
    priority = (request.form.get("priority") or "").strip()

    updates = {}
    if validate_status_value(status):
        updates["status"] = status
    if priority in EMERGENCY_PRIORITIES:
        updates["priority"] = priority

    if not updates:
        flash("No valid updates supplied.", "warning")
        return redirect(url_for("admin.admin_dashboard") + "#emergencies-panel")

    updated = db.update_emergency_request(emergency_id, updates)
    if not updated:
        flash("Emergency request not found.", "danger")
    else:
        flash(f"Emergency request #{emergency_id} updated.", "success")
    return redirect(url_for("admin.admin_dashboard") + "#emergencies-panel")


@admin_bp.route("/emergencies/<emergency_id>/delete", methods=["POST"])
@admin_required
def delete_emergency(emergency_id: str):
    db = get_db()
    if db.delete_emergency_request(emergency_id):
        flash("Emergency request deleted.", "info")
    else:
        flash("Emergency request not found.", "warning")
    return redirect(url_for("admin.admin_dashboard") + "#emergencies-panel")


@admin_bp.route("/inventory/update", methods=["POST"])
@admin_required
def update_inventory():
    db = get_db()
    blood_group = (request.form.get("blood_group") or "").strip().upper()
    bank_location = (request.form.get("bank_location") or "Central Blood Bank").strip()
    if blood_group not in BLOOD_GROUPS:
        flash("Invalid blood group specified.", "danger")
        return redirect(url_for("admin.admin_dashboard") + "#inventory-panel")

    try:
        units = int(request.form.get("units_available", 0))
        threshold = int(request.form.get("min_threshold", 5))
        if units < 0 or threshold < 1:
            raise ValueError
    except (ValueError, TypeError):
        flash("Units must be 0 or greater and threshold must be at least 1.", "danger")
        return redirect(url_for("admin.admin_dashboard") + "#inventory-panel")

    db.upsert_inventory(blood_group, units, threshold, bank_location)
    flash(f"Updated {blood_group} blood inventory to {units} unit(s).", "success")
    return redirect(url_for("admin.admin_dashboard") + "#inventory-panel")
