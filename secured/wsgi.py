#!/usr/bin/env python3
"""WSGI entry point for hosting the SECURED build on a PaaS (Render, Railway, Fly.io...).

Local lab use stays exactly as documented in the README (seed.py + app.py). A hosted
instance starts here instead:

    gunicorn wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4

Environment variables:
    SECRET_KEY             Flask session signing key (app.py falls back to a random one)
    DEMO_ADMIN_PASSWORD    admin password for the public demo database
    DEMO_PATIENT_PASSWORD  patient password for the public demo database
"""
import bootstrap

bootstrap.ensure_db()

from app import app as application  # noqa: E402  (import after the database exists)

if __name__ == "__main__":
    import os

    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
