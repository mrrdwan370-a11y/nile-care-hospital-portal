# Nile Care Hospital - Patient Appointments Portal

Course project for **Cybersecurity Basics**, **Option 2 - Secure Web Application**.

We act as the manager of a hospital that needs a patient appointments portal. We build the
application, attack it in a local lab, then secure it and show the difference.

| Folder | What it is |
| --- | --- |
| `vulnerable/` | The first build. Deliberately insecure: SQL injection, IDOR, MD5 passwords, no lockout. |
| `secured/` | The hardened build: parameterized SQL, bcrypt, role and ownership checks, CSRF, lockout, secure cookies, HTTPS, security headers. |
| `evidence/` | Real output from the attacks: sqlmap dumps, ZAP reports before and after, raw intercept-and-modify captures. |
| `docs/` | Documentation (DOCX/PDF) and the presentation (PPTX). |
| `recording/` | The recorded practical part (MP4). |

## Live demo

**<https://nilecare.pythonanywhere.com/>** - the secured build, running on PythonAnywhere.

It serves `secured/` exactly as it is in this repository. Its database is seeded by
`secured/bootstrap.py`, which takes the demo passwords from the environment, so the public
instance does **not** use the lab passwords printed further down. It is a free-tier course
demo with synthetic data only: everything entered there is visible to anyone with the link,
so do not put anything real into it.

## Run the vulnerable build

```bash
cd vulnerable
python3 -m pip install -r requirements.txt
python3 seed.py          # creates hospital_vulnerable.db with demo data
python3 app.py           # http://127.0.0.1:5000
```

## Run the secured build

```bash
cd secured
python3 -m pip install -r requirements.txt
python3 seed.py          # creates hospital_secured.db, bcrypt hashes
python3 app.py --https   # https://127.0.0.1:5001 with a self-signed certificate
# or: python3 app.py --http --port 5001   (plain HTTP, for a quick local look)
```

## Deploy the secured build

`secured/` also ships what a host needs:

```bash
cd secured
pip install -r requirements.txt          # Flask, bcrypt, gunicorn
export DEMO_ADMIN_PASSWORD='...'         # passwords for the public demo database
export DEMO_PATIENT_PASSWORD='...'
gunicorn wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4
```

`wsgi.py` seeds the database on first boot through `bootstrap.py`, which uses the same
synthetic data as `seed.py` but never the passwords from this file.

## Demo accounts

All data in this repository is synthetic. The addresses use `example.com` and the phone
numbers are invented.

| Username | Password | Role |
| --- | --- | --- |
| `admin` | `Admin@2026` | admin (clinic staff) |
| `omar` | `Patient@2026` | patient |
| `sara` | `Patient@2026` | patient |
| `mina` | `Patient@2026` | patient |

These are demo credentials for a throw-away local lab database. Do not reuse them anywhere.

## What was attacked

| Attack | Where | Evidence |
| --- | --- | --- |
| SQL injection (login bypass) | `POST /login`, `username` field | `evidence/sqlmap/`, `evidence/scanner/zap-before-report.html` |
| SQL injection (data extraction) | `GET /search?q=` | `evidence/sqlmap/01-search-dump-users.txt` |
| IDOR | `GET /appointment/<id>` | `evidence/interception/01-zap-intercepted-and-modified.txt` |
| Broken access control | `POST /admin/appointment/<id>/status` | same file |
| Brute force (no lockout) | `POST /login` | `evidence/attacks/` |
| Weak password storage | `users.password` (MD5) | sqlmap dump |
| Stored XSS | appointment reason field | `evidence/attacks/` |

## What changed in the secured build

Parameterized queries everywhere; bcrypt (cost 12) password hashing; server-side role
decorators on every staff route; ownership checks on appointment records; CSRF tokens on
every state-changing form; login lockout after 5 failures for 15 minutes; input validation
(dates, slots, departments, password policy, length limits); `HttpOnly`, `Secure` and
`SameSite=Lax` session cookies with a random per-boot secret key; HTTPS with a TLS
certificate; security headers (CSP, X-Frame-Options, nosniff, Referrer-Policy, HSTS); an
audit log of security events; no password hashes or SQL errors shown in the UI.

## Scan results

`evidence/scanner/` holds the OWASP ZAP reports taken before and after the fixes.

| | Before | After |
| --- | --- | --- |
| High | 1 (SQL Injection) | 0 |
| Medium | 18 (no CSRF tokens, no CSP, clickjacking) | 1 (reviewed false positive) |
| Low | 26 (cookie flags, missing headers, version banner) | 9 (server version banner only) |

## Rules we followed

Every attack in this repository ran against our own application on `127.0.0.1`. No external
system was touched. See `docs/` for the full documentation.
