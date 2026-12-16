"""JSON API endpoints for health monitoring and live statistics."""

from flask import Blueprint, jsonify

from app.db import get_db

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health")
def health():
    db = get_db()
    return jsonify({"status": "ok", "service": "BloodBridge", "database": db.backend_name})


@api_bp.route("/stats")
def live_stats():
    db = get_db()
    return jsonify(db.get_platform_stats())
