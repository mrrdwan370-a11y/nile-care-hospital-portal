---
title: "Nile Care Hospital - Patient Appointments Portal"
subtitle: "Cybersecurity Basics - Option 2: Secure Web Application"
author: "Team project - Cybersecurity Basics course"
date: "December 2026"
---

# 1. Organization and application

**Organization category:** Health.
**Organization:** Nile Care Hospital, a mid-size private hospital with five outpatient
departments (Cardiology, Dermatology, Orthopedics, Pediatrics, Neurology).
**Application:** a patient appointments portal. Patients register, sign in, book an
appointment with a doctor and follow the status of their visits. Clinic staff (the "admin"
role) see the whole schedule, confirm or cancel appointments, and manage accounts.

Before this portal the hospital took appointments by phone. The portal is the first system
that holds patient records outside the paper archive, which is exactly why it has to be
built and tested before it goes live.

# 2. Application features

The application is written in **Python with Flask** and stores its data in **SQLite**. It is
deliberately small so that every part of it can be attacked and defended in a course project.

| # | Feature | Page / route | What it does |
|---|---|---|---|
| F1 | Registration | `/register` | Creates a patient account: full name, username, email, phone, password |
| F2 | Login / logout | `/login`, `/logout` | Session-based sign-in for both roles |
| F3 | Patient dashboard | `/dashboard` | Lists only the signed-in patient's appointments |
| F4 | Staff dashboard | `/dashboard` (admin) | Counters plus every appointment in the hospital |
| F5 | Booking form | `/book` | Department, doctor, date, time slot, reason - the main user-input form |
| F6 | Appointment detail | `/appointment/<id>` | Full record of one visit, including patient name, email and phone |
| F7 | Doctor search | `/search?q=` | Free-text search over doctors, departments and specialties |
| F8 | Staff administration | `/admin/users` | Lists every account (the vulnerable build also shows password hashes) |
| F9 | Schedule management | `/admin/appointments` | Every appointment, with a control to change its status |
| F10 | Audit log (secured build only) | `/admin/audit` | Security events: logins, failures, lockouts, blocked access, CSRF rejections |

**Roles.** Two roles exist in the database (`users.role`): `patient` and `admin`. A patient
sees only their own appointments. An admin sees the whole schedule and the account list.
The role is stored in the session at login and must be re-checked on the server for every
protected request - which is one of the things the vulnerable build gets wrong on purpose.

**Database.** Three tables hold the organization's data: `users`, `doctors`, `appointments`.
The secured build adds `login_attempts` (for the lockout) and `audit_log`.

# 3. Assets of the application

| ID | Asset | Why it matters |
|---|---|---|
| A1 | User accounts (patient and staff) | Identity of every patient and every member of staff |
| A2 | Passwords and password hashes | Reuse of a leaked password compromises other systems |
| A3 | Sessions and session cookies | Whoever holds a valid cookie is that user |
| A4 | The database (patients, appointments, medical reasons) | Personal and health data; the most sensitive store in the app |
| A5 | Appointment records and their IDs | Reveal who is being treated, where and for what |
| A6 | The staff area (admin pages and actions) | Controls the whole schedule and the account list |
| A7 | The booking and search forms (user input) | The way into the database |
| A8 | The server and its configuration | Version banners, headers, TLS |
| A9 | Source code and secret keys | The session signing key and the code itself |
| A10 | The audit trail | Evidence of what happened, needed to investigate an incident |

# 4. Asset to feature and role mapping

| Asset | Feature(s) / page(s) | Patient | Admin (staff) |
|---|---|---|---|
| A1 accounts | F1, F2, F8 | create and use their own | see and manage all |
| A2 passwords | F1, F2, F8 | set and use their own | never see them |
| A3 session cookie | F2 to F10 | their own session | their own session |
| A4 database | all pages | indirect, through the forms | indirect, plus the account list |
| A5 appointment records | F3, F4, F6, F9 | **only their own** | all |
| A6 staff area | F8, F9, F10 | **no access** | full access |
| A7 input forms | F1, F5, F7 | booking and search | booking and search |
| A8 server | every request | n/a | n/a |
| A9 code and keys | deployment | n/a | n/a |
| A10 audit trail | F10 | no access | read |

The two bold cells are the access rules the whole project turns on. The vulnerable build
breaks both; the secured build enforces them.

# 5. Attacks that could affect these assets

| Asset | Attack | How it would work here |
|---|---|---|
| A2, A1 | Brute force / credential stuffing | No lockout and no delay, so a word list can be tried against `/login` |
| A2 | Weak password storage | Unsalted MD5 hashes fall to a dictionary in seconds |
| A4, A7 | SQL injection | Concatenating user input into SQL lets an attacker read or change the whole database |
| A5 | IDOR (insecure direct object reference) | Changing the number in `/appointment/<id>` shows another patient's record |
| A6 | Broken access control | A patient calling a staff route directly because the server never checks the role |
| A3 | Session hijacking | A cookie without `HttpOnly`, `Secure` or `SameSite`, over plain HTTP |
| A9 | Session forgery | A hard-coded, guessable `secret_key` allows a forged session cookie |
| A4, A7 | Cross-site scripting (XSS) | The free-text "reason" field rendered back as raw HTML |
| A6 | Cross-site request forgery (CSRF) | A staff member's browser tricked into posting a status change |
| A8 | Information disclosure | Server version banner, SQL error messages on the page |
| A10 | Repudiation | No logging at all, so an incident cannot be reconstructed |

# 6. Attacks performed, with evidence

All attacks ran against our own application on `127.0.0.1`, as the brief's rules require.
Nothing outside the lab machine was touched. The vulnerable build was running on
`127.0.0.1:5000` and the secured build on `127.0.0.1:5001` (HTTPS) and `:5002` (plain HTTP
for scanning).

## 6.1 SQL injection in the login form (manual, then automated)

The login query was built by string concatenation:

```python
sql = "SELECT * FROM users WHERE username = '%s' AND password = '%s'" % (username, md5(password))
```

Sending `username=admin' -- ` closes the string and comments out the password check:

```
$ curl -d "username=admin' -- &password=whatever" http://127.0.0.1:5000/login
HTTP 302  ->  http://127.0.0.1:5000/dashboard
```

The application let us in as the administrator without knowing the password. OWASP ZAP
also reported it independently as a **High** finding ("SQL Injection", `/login`).

## 6.2 SQL injection in the doctor search, exploited with sqlmap

The search page had the same defect in its `q` parameter. sqlmap confirmed the injection and
dumped the whole `users` table, including the password hashes:

```
$ python3 sqlmap/sqlmap.py -u "http://127.0.0.1:5000/search?q=cardio" --dbms=sqlite --dump -T users
Database: <current>
Table: users
[4 entries]
+----+-------------------------+------------------+---------+----------------------------------+----------+------------------+
| id | email                   | phone            | role    | password                         | username | full_name        |
+----+-------------------------+------------------+---------+----------------------------------+----------+------------------+
| 1  | admin@nilecare.example  | +20 100 111 2233 | admin   | ce5dec5f7d5cda41bd625bd6a23bb9aa | admin    | Dr. Hala Mansour |
| 2  | omar.redwan@example.com | +20 100 000 0002 | patient | 03cd86a8d1aef2e28d9a6ca9161706c8 | omar     | Omar Redwan      |
| 3  | sara.hassan@example.com | +20 101 555 8899 | patient | 03cd86a8d1aef2e28d9a6ca9161706c8 | sara     | Sara Hassan      |
| 4  | mina.fawzy@example.com  | +20 106 442 1177 | patient | 03cd86a8d1aef2e28d9a6ca9161706c8 | mina     | Mina Fawzy       |
+----+-------------------------+------------------+---------+----------------------------------+----------+------------------+
```

Full output: `evidence/sqlmap/01-search-dump-users.txt` (plus the CSV that sqlmap writes).
The hashes are unsalted MD5 - the three identical patient hashes show that two patients with
the same password produce the same hash.

## 6.3 Intercept and modify with OWASP ZAP (IDOR and broken access control)

ZAP ran as the intercepting proxy on `127.0.0.1:8090`. We signed in as the patient `omar`
through the proxy, then replayed requests through ZAP's request editor, changing one thing
at a time. Full raw request/response pairs: `evidence/interception/01-zap-intercepted-and-modified.txt`.

*Original request* - Omar's own appointment:

```
GET http://127.0.0.1:5000/appointment/1 HTTP/1.1
Cookie: session=...
-> HTTP/1.1 200 OK   (body contains "Omar Redwan")
```

*Modified request* - only the id changed, same cookie:

```
GET http://127.0.0.1:5000/appointment/3 HTTP/1.1
Cookie: session=...
-> HTTP/1.1 200 OK
   leaked in response body: Sara Hassan / sara.hassan@example.com / Knee pain after running
```

*Modified request* - a patient calling the staff-only status endpoint, with no CSRF token:

```
POST http://127.0.0.1:5000/admin/appointment/3/status HTTP/1.1
Content-Type: application/x-www-form-urlencoded
Content-Length: 16

status=cancelled
-> HTTP/1.1 302 FOUND  Location: /admin/appointments
```

The appointment was cancelled. A patient changed another patient's appointment.

## 6.4 Brute force with no lockout

Eight wrong passwords in a row against `/login` all returned `401` with no delay, no
lockout and no alert:

```
attempt with 'Winter2026' -> HTTP 401
attempt with 'Summer2026' -> HTTP 401
...
attempt with 'password1'  -> HTTP 401
```

## 6.5 Session cookie inspection

```
Set-Cookie: session=...; Path=/        <- no HttpOnly, no Secure, no SameSite
Server: Werkzeug/3.1.9 Python/3.10.12  <- version banner
```

## 6.6 Stored XSS

The booking "reason" field was rendered with `|safe`, so `<script>` in a reason executed for
every staff member who opened the appointment. (Same class of defect ZAP flags as
"User Controllable HTML Element Attribute".)

## 6.7 Vulnerability scan before securing

**Tool:** OWASP ZAP 2.17.1, spider + active scan, run against the vulnerable build.
Reports: `evidence/scanner/zap-before-report.html` (also `.json` and `.md`).

| Risk | Count | Findings |
|---|---|---|
| High | 1 | SQL Injection (`/login`) |
| Medium | 22 | Absence of Anti-CSRF Tokens (4), CSP Header Not Set (10), Missing Anti-clickjacking Header (7) |
| Low | 27 | Cookie No HttpOnly Flag, Cookie without SameSite, X-Content-Type-Options missing, server version leak |
| Informational | 66 | authentication request identified, user-agent fuzzing, potential XSS reflections |
| **Total** | **116** | |

Nikto could not run in this environment (its Perl dependency `XML::Writer` is not installable
without root), so ZAP covered both the scan and the intercept requirement. Burp Suite was not
available either.

# 7. Mitigation strategies applied

| Asset | Attack | Mitigation in the secured build |
|---|---|---|
| A4, A7 | SQL injection | Every query parameterized (`?` placeholders, no string building). SQL errors are no longer shown to the user. |
| A2 | Weak password storage | bcrypt with cost 12 and a per-password salt; password policy (10+ characters, upper, lower, digit) |
| A2, A1 | Brute force | Lockout: 5 failed logins for a username in 15 minutes, then `429` for 15 minutes; every attempt recorded |
| A5 | IDOR | Server-side ownership check: the record's `patient_id` must equal the session user, otherwise `403` |
| A6 | Broken access control | `@role_required("admin")` on every staff route and on the status action; the check runs on the server, not in the page |
| A3 | Session hijacking | `HttpOnly`, `Secure`, `SameSite=Lax`, 30-minute lifetime, `Cache-Control: no-store` for signed-in pages |
| A9 | Session forgery | Random 64-hex `secret_key` per boot (from the environment in production); session id rotated on login |
| A4, A7 | XSS | Jinja auto-escaping everywhere (no `\|safe`), plus a strict Content-Security-Policy |
| A6 | CSRF | A per-session token in every state-changing form, compared with `secrets.compare_digest`; missing or wrong token returns `400` |
| A8 | Information disclosure | Security headers: CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, HSTS over HTTPS |
| A8 | Sniffing | HTTPS with a TLS certificate (`app.py --https`) |
| A7 | Bad input | Validation of date (today to 180 days), time slot, department, doctor, length limits, `MAX_CONTENT_LENGTH`, no double booking |
| A10 | Repudiation | `audit_log` of logins, failures, lockouts, blocked IDOR attempts, CSRF rejections, appointment changes |
| A6 | Sensitive data exposure | Password hashes are never rendered in the admin panel |

Every mitigation is visible in `secured/app.py`; the vulnerable counterpart is kept in
`vulnerable/app.py` so the difference can be diffed line by line.

# 8. The same attacks against the secured build

| Attack | Vulnerable build | Secured build |
|---|---|---|
| `admin' -- ` in the login | `302` to the dashboard, signed in as admin | `401 Invalid username or password` |
| sqlmap on `/search?q=` | injection confirmed, `users` dumped | "all tested parameters do not appear to be injectable" |
| `/appointment/3` as Omar | `200`, another patient's record | `403`, "this appointment belongs to another patient" |
| `/admin/appointments` as a patient | `200`, the whole hospital schedule | `403` |
| POST `/book` without a CSRF token | accepted | `400` |
| 6th wrong password | `401`, unlimited attempts | `429`, account locked for 15 minutes |
| Session cookie | no HttpOnly / Secure / SameSite | `HttpOnly; Secure; SameSite=Lax` |
| Response headers | version banner, no security headers | CSP, X-Frame-Options, nosniff, HSTS, no banner leakage |

## 8.1 Vulnerability scan after securing

**Tool:** OWASP ZAP 2.17.1, fresh session, same spider + active scan, against the secured build.
Reports: `evidence/scanner/zap-after-report.html` (also `.json` and `.md`).

| Risk | Before | After |
|---|---|---|
| High | 1 | **0** |
| Medium | 22 | **1** (see note) |
| Low | 27 | **9** |
| Informational | 66 | 29 |
| **Total** | **116** | **39** |

The single remaining Medium is a ZAP "Format String Error" reflection on the search page.
We reviewed it: the application does not pass user input to any format string, and the same
parameter is parameterized in SQL, so it is a false positive from a fuzzing payload that the
page echoes back as text. The remaining Low findings are all the Werkzeug version banner,
which comes from the development server; in production the app would run behind a reverse
proxy that strips it.

# 9. Links

| Item | Link |
|---|---|
| Source code (both builds, public) | https://github.com/mrrdwan370-a11y/nile-care-hospital-portal |
| Scan report - before securing | `evidence/scanner/zap-before-report.html` (in the repository) |
| Scan report - after securing | `evidence/scanner/zap-after-report.html` (in the repository) |
| sqlmap output | `evidence/sqlmap/01-search-dump-users.txt` (in the repository) |
| Intercept / modify captures | `evidence/interception/01-zap-intercepted-and-modified.txt` (in the repository) |
| Recorded practical part | `recording/practical-demo.mp4` - **the team uploads this to the shared drive and puts the drive link here** |
| Live demo | not deployed: the secured build runs locally over HTTPS (`python3 app.py --https`) |

# 10. How to run it

Vulnerable build:

```bash
cd vulnerable && python3 -m pip install -r requirements.txt
python3 seed.py && python3 app.py      # http://127.0.0.1:5000
```

Secured build:

```bash
cd secured && python3 -m pip install -r requirements.txt
python3 seed.py && python3 app.py --https   # https://127.0.0.1:5001
```

Demo accounts (synthetic data, local lab database only):

| Username | Password | Role |
|---|---|---|
| `admin` | `Admin@2026` | admin |
| `omar` | `Patient@2026` | patient |
| `sara` | `Patient@2026` | patient |

# 11. Lessons as the manager

1. The cheapest bug to fix is the one you never ship: parameterized queries from the first
   commit would have removed the entire class of SQL injection.
2. Access control has to live on the server. Hiding a link is not a permission.
3. Passwords are not the place to save effort: bcrypt and a lockout are a few lines of code
   and they turn a leaked database and a brute-force run into a much smaller problem.
4. A scan before and after is what turns "we think it is secure" into evidence.
5. Logging is not optional: without the audit trail we could not have shown who cancelled an
   appointment during the test.
6. The remaining work is not technical: the team still has to upload the recording, present
   the journey, and decide whether the portal gets a real deployment with HTTPS and backups.
