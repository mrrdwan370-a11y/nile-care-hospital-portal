#!/usr/bin/env python3
"""
Nile Care Hospital - Patient Appointments Portal
================================================
*** VULNERABLE VERSION - FOR THE CYBERSECURITY BASICS COURSE PROJECT ***

This build is intentionally insecure. It is the "before" state used for the
attacks (SQL injection, IDOR, broken access control, weak password storage,
no lockout, insecure session cookie).

Run:  python3 seed.py && python3 app.py     ->  http://127.0.0.1:5000
"""
import hashlib
import os
import sqlite3

from flask import (Flask, flash, g, redirect, render_template, request,
                   session, url_for)

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "hospital_vulnerable.db")

app = Flask(__name__)
# VULN 1: hard-coded, guessable secret key -> session forgery is possible
app.secret_key = "secret123"
app.config.update(
    SESSION_COOKIE_HTTPONLY=False,   # VULN: cookie readable from JavaScript
    SESSION_COOKIE_SECURE=False,     # VULN: cookie sent over plain HTTP
    SESSION_COOKIE_SAMESITE=None,    # VULN: no SameSite protection
)

DEPARTMENTS = ["Cardiology", "Dermatology", "Orthopedics", "Pediatrics", "Neurology"]
SLOTS = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00"]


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


def md5(pw):
    """VULN 2: unsalted MD5 password storage."""
    return hashlib.md5(pw.encode()).hexdigest()


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    return db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


# --------------------------------------------------------------------------- #
# public pages
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    return render_template("index.html", departments=DEPARTMENTS)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        email = request.form.get("email", "")
        full_name = request.form.get("full_name", "")
        phone = request.form.get("phone", "")
        password = request.form.get("password", "")
        # VULN 3: no input validation, no password policy, no duplicate handling
        try:
            cur = db().execute(
                "INSERT INTO users (username, email, full_name, phone, password, role, created_at) "
                "VALUES ('%s', '%s', '%s', '%s', '%s', 'patient', datetime('now'))"
                % (username, email, full_name, phone, md5(password))
            )
            db().commit()
        except Exception as exc:
            return render_template("register.html", error="Registration failed: %s" % exc)
        session["uid"] = cur.lastrowid
        session["role"] = "patient"
        session["name"] = full_name or username
        flash("Welcome to Nile Care Hospital, %s" % (full_name or username))
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    sql = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # VULN 4: SQL injection in the login form (string concatenation)
        sql = ("SELECT * FROM users WHERE username = '%s' AND password = '%s'"
               % (username, md5(password)))
        try:
            row = db().execute(sql).fetchone()
        except Exception as exc:
            return render_template("login.html", error="SQL error: %s" % exc, sql=sql)
        if row:
            session["uid"] = row["id"]
            session["role"] = row["role"]
            session["name"] = row["full_name"] or row["username"]
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid username or password", sql=sql)
    return render_template("login.html", sql=sql)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# --------------------------------------------------------------------------- #
# patient area
# --------------------------------------------------------------------------- #
@app.route("/dashboard")
def dashboard():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    if u["role"] == "admin":
        rows = [dict(r) for r in db().execute(
            "SELECT a.*, us.full_name FROM appointments a "
            "JOIN users us ON us.id = a.patient_id ORDER BY a.appt_date, a.appt_time").fetchall()]
        stats = {
            "appointments": len(rows),
            "patients": db().execute("SELECT COUNT(*) c FROM users WHERE role='patient'").fetchone()["c"],
            "doctors": db().execute("SELECT COUNT(*) c FROM doctors").fetchone()["c"],
            "pending": len([r for r in rows if r["status"] == "pending"]),
        }
        return render_template("dashboard_admin.html", rows=rows, stats=stats)
    rows = [dict(r) for r in db().execute(
        "SELECT * FROM appointments WHERE patient_id = ? ORDER BY appt_date, appt_time",
        (u["id"],)).fetchall()]
    return render_template("dashboard.html", rows=rows, user=u)


@app.route("/book", methods=["GET", "POST"])
def book():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    doctors = [dict(r) for r in db().execute("SELECT * FROM doctors ORDER BY department, name").fetchall()]
    if request.method == "POST":
        doctor = request.form.get("doctor", "")
        department = request.form.get("department", "")
        appt_date = request.form.get("appt_date", "")
        appt_time = request.form.get("appt_time", "")
        reason = request.form.get("reason", "")
        # VULN 5: no validation of date/time/department, no double-booking check
        db().execute(
            "INSERT INTO appointments (patient_id, doctor, department, appt_date, appt_time, reason, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', datetime('now'))",
            (u["id"], doctor, department, appt_date, appt_time, reason))
        db().commit()
        flash("Appointment request submitted. The clinic will confirm it shortly.")
        return redirect(url_for("dashboard"))
    return render_template("book.html", doctors=doctors, departments=DEPARTMENTS, slots=SLOTS)


@app.route("/appointment/<int:aid>")
def appointment(aid):
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    # VULN 6: IDOR - no ownership check, any id in the URL returns that record
    row = db().execute(
        "SELECT a.*, us.full_name, us.email, us.phone FROM appointments a "
        "JOIN users us ON us.id = a.patient_id WHERE a.id = ?", (aid,)).fetchone()
    if not row:
        return render_template("error.html", msg="Appointment not found"), 404
    return render_template("appointment.html", a=dict(row))


@app.route("/search")
def search():
    q = request.args.get("q", "")
    # VULN 7: SQL injection in the doctor search (string concatenation)
    sql = ("SELECT * FROM doctors WHERE name LIKE '%%%s%%' OR department LIKE '%%%s%%' "
           "OR specialty LIKE '%%%s%%'" % (q, q, q))
    error = None
    try:
        doctors = [dict(r) for r in db().execute(sql).fetchall()]
    except Exception as exc:
        doctors = []
        error = "SQL error: %s" % exc
    return render_template("search.html", q=q, doctors=doctors, error=error, sql=sql)


# --------------------------------------------------------------------------- #
# admin area
# --------------------------------------------------------------------------- #
@app.route("/admin/users")
def admin_users():
    u = current_user()
    if not u:
        return redirect(url_for("login"))
    if u["role"] != "admin":
        return render_template("error.html", msg="Administrators only"), 403
    # VULN 8: password hashes are displayed in the admin panel
    users = [dict(r) for r in db().execute(
        "SELECT id, username, email, full_name, phone, role, password FROM users ORDER BY id").fetchall()]
    return render_template("admin_users.html", users=users)


@app.route("/admin/appointments")
def admin_appointments():
    # VULN 9: broken access control - no role check on this admin page at all
    if not session.get("uid"):
        return redirect(url_for("login"))
    rows = [dict(r) for r in db().execute(
        "SELECT a.*, us.full_name, us.email FROM appointments a "
        "JOIN users us ON us.id = a.patient_id ORDER BY a.id").fetchall()]
    return render_template("admin_appointments.html", rows=rows)


@app.route("/admin/appointment/<int:aid>/status", methods=["POST"])
def admin_set_status(aid):
    # VULN 10: no role check, no CSRF token
    status = request.form.get("status", "confirmed")
    db().execute("UPDATE appointments SET status = ? WHERE id = ?", (status, aid))
    db().commit()
    return redirect(url_for("admin_appointments"))


if __name__ == "__main__":
    print("Nile Care Hospital - VULNERABLE build on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
