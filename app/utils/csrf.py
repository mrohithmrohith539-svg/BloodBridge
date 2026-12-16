"""Lightweight session-based CSRF protection helper."""

import hmac
import secrets
from flask import abort, request, session


def generate_csrf_token() -> str:
    """Return or create the per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Validate CSRF token on state-changing POST requests."""
    if request.method != "POST":
        return
    session_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not session_token or not submitted_token:
        abort(403, description="Missing CSRF security token. Please refresh and try again.")
    if not hmac.compare_digest(str(session_token), str(submitted_token)):
        abort(403, description="Invalid CSRF security token. Please refresh and try again.")
