"""User Dashboard blueprint."""

from flask import Blueprint, render_template

from app.db import get_db
from app.db.base import AVAILABILITY_STATUSES, BLOOD_GROUPS, REQUEST_STATUSES
from app.utils.auth_helpers import get_current_session_user
from app.utils.privacy import sanitize_donor_public, sanitize_request_public

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
def user_dashboard():
    db = get_db()
    stats = db.get_platform_stats()
    all_donors = db.list_donors()
    donors = [sanitize_donor_public(d) for d in all_donors[:12]]
    blood_requests = [sanitize_request_public(r) for r in db.list_blood_requests()[:10]]
    emergencies = [sanitize_request_public(e) for e in db.list_emergency_requests()[:8]]

    availability_counts = {status: 0 for status in AVAILABILITY_STATUSES}
    for donor in all_donors:
        st = donor.get("availability_status", "Available")
        availability_counts[st] = availability_counts.get(st, 0) + 1

    current_user = get_current_session_user()
    my_requests = []
    if current_user:
        my_requests = [
            sanitize_request_public(r)
            for r in db.list_blood_requests(user_id=current_user["id"])
        ]

    return render_template(
        "dashboard.html",
        stats=stats,
        donors=donors,
        blood_requests=blood_requests,
        emergencies=emergencies,
        my_requests=my_requests,
        blood_groups=BLOOD_GROUPS,
        availability_counts=availability_counts,
        request_statuses=REQUEST_STATUSES,
    )
