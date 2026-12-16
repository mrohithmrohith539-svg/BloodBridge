"""Authentication routes for Users and Administrators (RBAC)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db
from app.utils.auth_helpers import (
    get_current_session_user,
    login_session,
    logout_session,
)
from app.utils.validators import validate_signup_form

auth_bp = Blueprint("auth", __name__)


def _safe_next_url(target: str, fallback: str) -> str:
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return fallback


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    current = get_current_session_user()
    if current:
        if current["role"] in ("admin", "super_admin"):
            return redirect(url_for("admin.admin_dashboard"))
        return redirect(url_for("dashboard.user_dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        next_url = _safe_next_url(request.form.get("next", ""), url_for("dashboard.user_dashboard"))

        db = get_db()
        user = db.get_user_by_email(email)
        if user and check_password_hash(user["password_hash"], password):
            login_session(user, user.get("role", "user"))
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(next_url)

        flash("Invalid email or password. Please check your credentials.", "danger")

    return render_template("auth/login.html", next_url=request.args.get("next", ""))


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if get_current_session_user():
        return redirect(url_for("dashboard.user_dashboard"))

    form_data = {}
    if request.method == "POST":
        form_data = request.form.to_dict()
        cleaned, errors = validate_signup_form(form_data)
        db = get_db()

        if not errors and db.get_user_by_email(cleaned["email"]):
            errors.append("An account with this email address already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            user = db.create_user(
                {
                    "full_name": cleaned["full_name"],
                    "email": cleaned["email"],
                    "password_hash": generate_password_hash(cleaned["password"]),
                    "role": "user",
                    "city": cleaned["city"],
                    "phone": cleaned["phone"],
                }
            )
            login_session(user, "user")
            flash("Account created successfully! Welcome to BloodBridge.", "success")
            return redirect(url_for("dashboard.user_dashboard"))

    return render_template("auth/signup.html", form_data=form_data)


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    current = get_current_session_user()
    if current and current["role"] in ("admin", "super_admin"):
        return redirect(url_for("admin.admin_dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        next_url = _safe_next_url(request.form.get("next", ""), url_for("admin.admin_dashboard"))

        db = get_db()
        admin = db.get_admin_by_email(email)
        if admin and check_password_hash(admin["password_hash"], password):
            login_session(admin, admin.get("role", "admin"))
            flash(f"Administrator session started for {admin['full_name']}.", "success")
            return redirect(next_url)

        flash("Invalid administrator credentials. Access denied.", "danger")

    return render_template("admin/login.html", next_url=request.args.get("next", ""))


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    logout_session()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("public.home"))
