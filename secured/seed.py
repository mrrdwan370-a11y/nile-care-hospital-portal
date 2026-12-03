#!/usr/bin/env python3
"""Create and seed the secured database (bcrypt password hashes)."""
import os
import sqlite3

import bcrypt

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "hospital_secured.db")


def hp(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt(rounds=12)).decode()


SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    full_name TEXT,
    phone TEXT,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'patient',
    created_at TEXT
);
CREATE TABLE doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    specialty TEXT,
    room TEXT
);
CREATE TABLE appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor TEXT,
    department TEXT,
    appt_date TEXT,
    appt_time TEXT,
    reason TEXT,
    status TEXT DEFAULT 'pending',
    created_at TEXT
);
CREATE TABLE login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    ip TEXT,
    success INTEGER,
    ts TEXT
);
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    event TEXT,
    detail TEXT,
    ip TEXT
);
"""

USERS = [
    ("admin", "admin@nilecare.example", "Dr. Hala Mansour", "+20 100 111 2233", "Admin@2026", "admin"),
    ("omar", "omar.redwan@example.com", "Omar Redwan", "+20 100 000 0002", "Patient@2026", "patient"),
    ("sara", "sara.hassan@example.com", "Sara Hassan", "+20 101 555 8899", "Patient@2026", "patient"),
    ("mina", "mina.fawzy@example.com", "Mina Fawzy", "+20 106 442 1177", "Patient@2026", "patient"),
]

DOCTORS = [
    ("Dr. Yasmine Adel", "Cardiology", "Interventional cardiology", "B-204"),
    ("Dr. Karim Fouad", "Dermatology", "Clinical dermatology", "A-110"),
    ("Dr. Nadia Selim", "Orthopedics", "Sports injuries", "C-302"),
    ("Dr. Tarek Amin", "Pediatrics", "Pediatric care", "A-118"),
    ("Dr. Laila Hosny", "Neurology", "Headache clinic", "C-210"),
]

APPOINTMENTS = [
    (2, "Dr. Yasmine Adel", "Cardiology", "2026-12-08", "10:00",
     "Follow-up for blood pressure medication", "confirmed"),
    (2, "Dr. Karim Fouad", "Dermatology", "2026-12-15", "14:00",
     "Persistent rash on both arms", "pending"),
    (3, "Dr. Nadia Selim", "Orthopedics", "2026-12-09", "11:00",
     "Knee pain after running, needs X-ray review", "confirmed"),
    (4, "Dr. Tarek Amin", "Pediatrics", "2026-12-10", "09:00",
     "Child annual check-up and vaccination record", "pending"),
    (3, "Dr. Yasmine Adel", "Cardiology", "2026-12-20", "15:00",
     "Palpitations while resting", "pending"),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    for u in USERS:
        con.execute("INSERT INTO users (username,email,full_name,phone,password,role,created_at) "
                    "VALUES (?,?,?,?,?,?,datetime('now'))",
                    (u[0], u[1], u[2], u[3], hp(u[4]), u[5]))
    con.executemany("INSERT INTO doctors (name,department,specialty,room) VALUES (?,?,?,?)", DOCTORS)
    con.executemany("INSERT INTO appointments (patient_id,doctor,department,appt_date,appt_time,reason,status,created_at) "
                    "VALUES (?,?,?,?,?,?,?,datetime('now'))", APPOINTMENTS)
    con.commit()
    con.close()
    print("seeded", DB)


if __name__ == "__main__":
    main()
