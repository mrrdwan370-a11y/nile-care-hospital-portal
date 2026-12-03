#!/usr/bin/env python3
"""Seed the database for a PUBLIC demo instance.

seed.py ships the lab demo passwords that the README publishes. A public instance must
not use them, so this seeds exactly the same synthetic data with passwords supplied by
the hosting environment:

    DEMO_ADMIN_PASSWORD    password for the `admin` account
    DEMO_PATIENT_PASSWORD  password for the patient accounts

Everything else (schema, doctors, appointments, users) comes from seed.py, so the lab
and the public instance never drift apart.
"""
import os
import sqlite3

import bcrypt

from seed import APPOINTMENTS, DOCTORS, SCHEMA

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "hospital_secured.db")


def hp(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt(rounds=12)).decode()


def ensure_db():
    """Create and seed the database once; later calls are a no-op."""
    if os.path.exists(DB):
        return DB
    admin_pw = os.environ.get("DEMO_ADMIN_PASSWORD")
    patient_pw = os.environ.get("DEMO_PATIENT_PASSWORD")
    if not admin_pw or not patient_pw:
        raise RuntimeError("DEMO_ADMIN_PASSWORD and DEMO_PATIENT_PASSWORD must be set "
                           "before the public demo database is seeded")

    users = [
        ("admin", "admin@nilecare.example", "Dr. Hala Mansour", "+20 100 111 2233", admin_pw, "admin"),
        ("omar", "omar.redwan@example.com", "Omar Redwan", "+20 100 000 0002", patient_pw, "patient"),
        ("sara", "sara.hassan@example.com", "Sara Hassan", "+20 101 555 8899", patient_pw, "patient"),
        ("mina", "mina.fawzy@example.com", "Mina Fawzy", "+20 106 442 1177", patient_pw, "patient"),
    ]

    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    for u in users:
        con.execute("INSERT INTO users (username,email,full_name,phone,password,role,created_at) "
                    "VALUES (?,?,?,?,?,?,datetime('now'))",
                    (u[0], u[1], u[2], u[3], hp(u[4]), u[5]))
    con.executemany("INSERT INTO doctors (name,department,specialty,room) VALUES (?,?,?,?)", DOCTORS)
    con.executemany("INSERT INTO appointments (patient_id,doctor,department,appt_date,appt_time,reason,status,created_at) "
                    "VALUES (?,?,?,?,?,?,?,datetime('now'))", APPOINTMENTS)
    con.commit()
    con.close()
    print("public demo database seeded:", DB)
    return DB


if __name__ == "__main__":
    ensure_db()
