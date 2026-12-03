#!/usr/bin/env python3
"""
Nile Care Hospital - Patient Appointments Portal
================================================
*** SECURED VERSION - FOR THE CYBERSECURITY BASICS COURSE PROJECT ***

Mitigations applied against the attacks performed on the vulnerable build:
parameterized SQL, bcrypt password hashing, server-side role and ownership
checks, CSRF tokens, login lockout, input validation, security headers,
secure session cookies and HTTPS.

Run:  python3 seed.py && python3 app.py --https     -> https://127.0.0.1:5001
      python3 seed.py && python3 app.py --http      -> http://127.0.0.1:5001
"""
import argparse
import datetime as dt
import os
import re
import secrets
import sqlite3

import bcrypt
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "hospital_secured.db")

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
SESSION_MINUTES = 30

DEPARTMENTS = ["Cardiology", "Dermatology", "Orthopedics", "Pediatrics", "Neurology"]
SLOTS = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00"]
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

app = Flask(__name__)
# SECURE: random per-boot secret, supplied by the environment in production
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,        # cookie hidden from JavaScript
    SESSION_COOKIE_SAMESITE="Lax",       # blocks cross-site form posts
    SESSION_COOKIE_SECURE=True,          # cookie only over HTTPS
    PERMANENT_SESSION_LIFETIME=dt.timedelta(minutes=SESSION_MINUTES),
    MAX_CONTENT_LENGTH=256 * 1024,
)


# --------------------------------------------------------------------------- #
# infrastructure
# --------------------------------------------------------------------------- #
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(exc=None):
    d = g.pop("db", None)
    if d is not None:
        d.close()


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self'; img-src 'self' data:; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
    if request.is_secure:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if session.get("uid"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "-").split(",")[0].strip()


def audit(event, detail=""):
    try:
        db().execute("INSERT INTO audit_log (ts, event, detail, ip) VALUES (datetime('now'), ?, ?, ?)",
                     (event, detail[:300], client_ip()))
        db().commit()
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# auth helpers
# --------------------------------------------------------------------------- #
def csrf_token():
    tok = session.get("csrf")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["csrf"] = tok
    return tok


app.jinja_env.globals["csrf_token"] = csrf_token


def check_csrf():
    tok = session.get("csrf")
    sent = request.form.get("csrf_token", "")
    if not tok or not sent or not secrets.compare_digest(tok, sent):
        audit("csrf_rejected", request.path)
        abort(400, description="Invalid or missing CSRF token.")


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def inner(*a, **kw):
        if not session.get("uid"):
            return redirect(url_for("login"))
        return fn(*a, **kw)
    return inner


def role_required(role):
    from functools import wraps

    def deco(fn):
        @wraps(fn)
        def inner(*a, **kw):
            if not session.get("uid"):
                return redirect(url_for("login"))
            if session.get("role") != role:
                audit("access_denied", "%s role=%s" % (request.path, session.get("role")))
                abort(403, description="You do not have permission to open this page.")
            return fn(*a, **kw)
        return inner
    return deco


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    return db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def hash_password(pw):
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(pw, stored):
    try:
        return bcrypt.checkpw(pw.encode(), stored.encode())
    except (ValueError, TypeError):
        return False


def login_locked(username):
    row = db().execute(
        "SELECT COUNT(*) c, MAX(ts) last FROM login_attempts "
        "WHERE username = ? AND success = 0 AND ts >= datetime('now', ?)",
        (username, "-%d minutes" % LOCKOUT_MINUTES)).fetchone()
    return row["c"] >= MAX_FAILED_LOGINS


def record_attempt(username, success):
    db().execute("INSERT INTO login_attempts (username, ip, success, ts) VALUES (?, ?, ?, datetime('now'))",
                 (username[:64], client_ip(), 1 if success else 0))
    db().commit()


def password_problem(pw):
    if len(pw) < 10:
        return "Password must be at least 10 characters long."
    if not re.search(r"[A-Z]", pw) or not re.search(r"[a-z]", pw) or not re.search(r"\d", pw):
        return "Password must include upper case, lower case and a digit."
    return None


# --------------------------------------------------------------------------- #
# public pages
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    return render_template("index.html", departments=DEPARTMENTS)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        check_csrf()
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip()
        full_name = (request.form.get("full_name") or "").strip()[:80]
        phone = (request.form.get("phone") or "").strip()[:32]
        password = request.form.get("password") or ""
        error = None
        if not USERNAME_RE.match(username):
            error = "Username must be 3-32 characters: letters, digits, dot, dash or underscore."
        elif not EMAIL_RE.match(email):
            error = "Enter a valid email address."
        elif not full_name:
            error = "Enter your full name."
        else:
            error = password_problem(password)
        if error:
            return render_template("register.html", error=error, form=request.form), 400
        try:
            cur = db().execute(
                "INSERT INTO users (username, email, full_name, phone, password, role, created_at) "
                "VALUES (?, ?, ?, ?, ?, 'patient', datetime('now'))",
                (username, email, full_name, phone, hash_password(password)))
            db().commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="That username is already taken.", form=request.form), 400
        session.clear()
        session["uid"] = cur.lastrowid
        session["role"] = "patient"
        session["name"] = full_name
        session.permanent = True
        audit("register", username)
        flash("Welcome to Nile Care Hospital, %s" % full_name)
        return redirect(url_for("dashboard"))
    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if login_locked(username):
            audit("login_locked", username)
            return render_template("login.html",
                                   error="Too many failed attempts. This account is locked for %d minutes."
                                         % LOCKOUT_MINUTES), 429
        # SECURE: parameterized query, bcrypt verification
        row = db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row and verify_password(password, row["password"]):
            record_attempt(username, True)
            session.clear()
            session["uid"] = row["id"]
            session["role"] = row["role"]
            session["name"] = row["full_name"] or row["username"]
            session["csrf"] = secrets.token_urlsafe(32)
            session.permanent = True
            audit("login_success", username)
            return redirect(url_for("dashboard"))
        record_attempt(username, False)
        audit("login_failed", username)
        return render_template("login.html", error="Invalid username or password."), 401
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    check_csrf()
    audit("logout", session.get("name", ""))
    session.clear()
    return redirect(url_for("index"))


# --------------------------------------------------------------------------- #
# patient area
# --------------------------------------------------------------------------- #
@app.route("/dashboard")
@login_required
def dashboard():
    u = current_user()
    if u["role"] == "admin":
        rows = [dict(r) for r in db().execute(
            "SELECT a.*, us.full_name FROM appointments a "
            "JOIN users us ON us.id = a.patient_id ORDER BY a.appt_date, a.appt_time").fetchall()]
        stats = {
            "appointments": len(rows),
            "patients": db().execute("SELECT COUNT(*) c FROM users WHERE role = 'patient'").fetchone()["c"],
            "doctors": db().execute("SELECT COUNT(*) c FROM doctors").fetchone()["c"],
            "pending": len([r for r in rows if r["status"] == "pending"]),
        }
        return render_template("dashboard_admin.html", rows=rows, stats=stats)
    rows = [dict(r) for r in db().execute(
        "SELECT * FROM appointments WHERE patient_id = ? ORDER BY appt_date, appt_time",
        (u["id"],)).fetchall()]
    return render_template("dashboard.html", rows=rows, user=u)


@app.route("/book", methods=["GET", "POST"])
@login_required
def book():
    u = current_user()
    doctors = [dict(r) for r in db().execute("SELECT * FROM doctors ORDER BY department, name").fetchall()]
    today = dt.date.today()
    if request.method == "POST":
        check_csrf()
        doctor = (request.form.get("doctor") or "").strip()[:80]
        department = (request.form.get("department") or "").strip()
        appt_date = (request.form.get("appt_date") or "").strip()
        appt_time = (request.form.get("appt_time") or "").strip()
        reason = (request.form.get("reason") or "").strip()[:500]
        known_doctors = {d["name"] + " \u2014 " + d["department"] for d in doctors}
        error = None
        try:
            d = dt.datetime.strptime(appt_date, "%Y-%m-%d").date()
        except ValueError:
            d = None
            error = "Enter a valid date."
        if not error and doctor not in known_doctors:
            error = "Choose a doctor from the list."
        if not error and department not in DEPARTMENTS:
            error = "Choose a department from the list."
        if not error and appt_time not in SLOTS:
            error = "Choose one of the available time slots."
        if not error and (d < today or d > today + dt.timedelta(days=180)):
            error = "Appointments can be booked from today up to 180 days ahead."
        if not error:
            clash = db().execute(
                "SELECT 1 FROM appointments WHERE doctor = ? AND appt_date = ? AND appt_time = ? "
                "AND status != 'cancelled'", (doctor, appt_date, appt_time)).fetchone()
            if clash:
                error = "That slot is already taken. Please pick another time."
        if error:
            return render_template("book.html", doctors=doctors, departments=DEPARTMENTS,
                                   slots=SLOTS, error=error, form=request.form), 400
        db().execute(
            "INSERT INTO appointments (patient_id, doctor, department, appt_date, appt_time, reason, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', datetime('now'))",
            (u["id"], doctor, department, appt_date, appt_time, reason))
        db().commit()
        audit("appointment_created", "%s %s" % (doctor, appt_date))
        flash("Appointment request submitted. The clinic will confirm it shortly.")
        return redirect(url_for("dashboard"))
    return render_template("book.html", doctors=doctors, departments=DEPARTMENTS, slots=SLOTS, form={})


@app.route("/appointment/<int:aid>")
@login_required
def appointment(aid):
    u = current_user()
    # SECURE: parameterized query plus an ownership check (fixes the IDOR)
    row = db().execute(
        "SELECT a.*, us.full_name, us.email, us.phone FROM appointments a "
        "JOIN users us ON us.id = a.patient_id WHERE a.id = ?", (aid,)).fetchone()
    if not row:
        abort(404)
    if row["patient_id"] != u["id"] and u["role"] != "admin":
        audit("idor_blocked", "user=%s appointment=%s" % (u["username"], aid))
        abort(403, description="This appointment belongs to another patient.")
    return render_template("appointment.html", a=dict(row))


@app.route("/search")
def search():
    # SECURE: the doctor directory is intentionally public, like a hospital website
    q = (request.args.get("q") or "").strip()[:64]
    # SECURE: parameterized LIKE query (fixes the search SQL injection)
    like = "%" + q + "%"
    doctors = [dict(r) for r in db().execute(
        "SELECT * FROM doctors WHERE name LIKE ? OR department LIKE ? OR specialty LIKE ? "
        "ORDER BY department, name", (like, like, like)).fetchall()]
    return render_template("search.html", q=q, doctors=doctors)


# --------------------------------------------------------------------------- #
# admin area
# --------------------------------------------------------------------------- #
@app.route("/admin/users")
@role_required("admin")
def admin_users():
    # SECURE: password hashes are never rendered
    users = [dict(r) for r in db().execute(
        "SELECT id, username, email, full_name, phone, role, created_at FROM users ORDER BY id").fetchall()]
    return render_template("admin_users.html", users=users)


@app.route("/admin/appointments")
@role_required("admin")
def admin_appointments():
    rows = [dict(r) for r in db().execute(
        "SELECT a.*, us.full_name, us.email FROM appointments a "
        "JOIN users us ON us.id = a.patient_id ORDER BY a.id").fetchall()]
    return render_template("admin_appointments.html", rows=rows)


@app.route("/admin/appointment/<int:aid>/status", methods=["POST"])
@role_required("admin")
def admin_set_status(aid):
    check_csrf()
    status = request.form.get("status", "")
    if status not in ("pending", "confirmed", "cancelled"):
        abort(400, description="Unknown status.")
    db().execute("UPDATE appointments SET status = ? WHERE id = ?", (status, aid))
    db().commit()
    audit("appointment_status", "%s -> %s" % (aid, status))
    return redirect(url_for("admin_appointments"))


@app.route("/admin/audit")
@role_required("admin")
def admin_audit():
    rows = [dict(r) for r in db().execute(
        "SELECT * FROM audit_log ORDER BY id DESC LIMIT 100").fetchall()]
    return render_template("admin_audit.html", rows=rows)


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(429)
def handle_error(err):
    return render_template("error.html",
                           code=err.code,
                           msg=err.description or "Request could not be completed."), err.code


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5001)
    ap.add_argument("--https", action="store_true", help="serve over TLS with a self-signed certificate")
    ap.add_argument("--http", action="store_true", help="serve over plain HTTP (demo only; Secure cookies need HTTPS)")
    args = ap.parse_args()
    if args.http:
        app.config["SESSION_COOKIE_SECURE"] = False
    ctx = "adhoc" if (args.https and not args.http) else None
    scheme = "https" if ctx else "http"
    print("Nile Care Hospital - SECURED build on %s://127.0.0.1:%d" % (scheme, args.port))
    app.run(host="127.0.0.1", port=args.port, debug=False, ssl_context=ctx)
