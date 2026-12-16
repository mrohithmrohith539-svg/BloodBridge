"""Flask application factory for BloodBridge."""

import os
from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import Config
from app.db import create_db_backend, get_db
from app.routes.admin import admin_bp
from app.routes.api import api_bp
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.public import public_bp
from app.utils.auth_helpers import get_current_session_user, is_admin_session
from app.utils.csrf import generate_csrf_token, validate_csrf


def create_app(config_object=Config) -> Flask:
    """Create and configure the BloodBridge Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    # Support running behind Nginx / Render reverse proxy with HTTPS termination
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    if app.config.get("FLASK_ENV") == "production" and not app.config.get("SECRET_KEY_FROM_ENV"):
        app.logger.warning(
            "SECRET_KEY environment variable is not set; using an ephemeral per-process key."
        )

    os.makedirs(app.instance_path, exist_ok=True)
    app.extensions["bloodbridge_db"] = create_db_backend(app)

    @app.before_request
    def _enforce_csrf() -> None:
        if app.config.get("WTF_CSRF_ENABLED", True):
            validate_csrf()

    @app.context_processor
    def _inject_template_globals():
        db = get_db()
        active_emergencies = sum(
            1
            for e in db.list_emergency_requests()
            if e.get("status") in ("Pending", "Matched")
        )
        return {
            "csrf_token": generate_csrf_token,
            "current_user": get_current_session_user(),
            "is_admin": is_admin_session(),
            "active_emergency_badge": active_emergencies,
            "db_backend_name": db.backend_name,
        }

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html", error=error), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html", error=error), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("errors/500.html", error=error), 500

    return app
