"""Role-based access control (RBAC) and session management helpers."""

from functools import wraps
from typing import Any, Callable, Dict, Optional
from flask import abort, flash, redirect, request, session, url_for


def get_current_session_user() -> Optional[Dict[str, Any]]:
    """Return the authenticated user/admin metadata stored in Flask session."""
    user_id = session.get("auth_id")
    if not user_id:
        return None
    return {
        "id": user_id,
        "full_name": session.get("auth_name", "User"),
        "email": session.get("auth_email", ""),
        "role": session.get("auth_role", "user"),
    }


def is_admin_session() -> bool:
    """Return True if the active session belongs to an authenticated administrator."""
    return session.get("auth_role") in ("admin", "super_admin") and bool(session.get("auth_id"))


def login_session(account: Dict[str, Any], role: str) -> None:
    """Establish an authenticated user or admin session."""
    session.clear()
    session["auth_id"] = account["id"]
    session["auth_name"] = account["full_name"]
    session["auth_email"] = account["email"]
    session["auth_role"] = role


def logout_session() -> None:
    """Clear the authenticated session cleanly."""
    session.clear()


def login_required(view: Callable) -> Callable:
    """Require any authenticated account (user or admin)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not get_current_session_user():
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view: Callable) -> Callable:
    """Require an authenticated administrator account (strict RBAC)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        current = get_current_session_user()
        if not current:
            flash("Administrator authentication is required to access the Admin Portal.", "warning")
            return redirect(url_for("auth.admin_login", next=request.path))
        if current["role"] not in ("admin", "super_admin"):
            abort(403)
        return view(*args, **kwargs)

    return wrapped
