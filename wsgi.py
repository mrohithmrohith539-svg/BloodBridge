"""Production WSGI entry point for Gunicorn / Amazon EC2."""

from app import create_app

app = create_app()
