#!/usr/bin/env python3
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

W, H = Inches(13.333), Inches(7.5)
DARK = RGBColor(0x0B, 0x12, 0x20)
LIGHT = RGBColor(0xF6, 0xFA, 0xFA)
INK = RGBColor(0x12, 0x21, 0x2B)
MUTED = RGBColor(0x5B, 0x72, 0x80)
TEAL = RGBColor(0x0D, 0x7A, 0x75)
TEAL_L = RGBColor(0x8F, 0xD9, 0xD2)
AMBER = RGBColor(0xB2, 0x6A, 0x00)
MONO_BG = RGBColor(0x0F, 0x1A, 0x20)
MONO_FG = RGBColor(0xCF, 0xE6, 0xE4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
blank = prs.slide_layouts[6]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def tb(slide, x, y, w, h, text, size=18, color=INK, bold=False, font=FONT,
       align=PP_ALIGN.LEFT, space_after=6, line=1.15):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.name = font
        r.font.color.rgb = color
    return box


def eyebrow(slide, text, color=TEAL):
    tb(slide, Inches(0.9), Inches(0.55), Inches(11.5), Inches(0.3), text.upper(), 12, color, True)


def title(slide, text, color=INK, size=34):
    tb(slide, Inches(0.9), Inches(0.9), Inches(11.5), Inches(1.0), text, size, color, True)


def bullets(slide, items, x=Inches(0.9), y=Inches(2.0), w=Inches(11.5), size=17, color=INK):
    box = slide.shapes.add_textbox(x, y, w, Inches(4.6))
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_top = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(11); p.line_spacing = 1.2
        r = p.add_run(); r.text = "\u2022  " + it
        r.font.size = Pt(size); r.font.name = FONT; r.font.color.rgb = color


def mono(slide, x, y, w, h, text, size=12):
    box = slide.shapes.add_textbox(x, y, w, h)
    box.fill.solid(); box.fill.fore_color.rgb = MONO_BG
    box.line.color.rgb = RGBColor(0x1E, 0x33, 0x3B)
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.18); tf.margin_top = Inches(0.14)
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2); p.line_spacing = 1.05
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.name = "Consolas"; r.font.color.rgb = MONO_FG


def table(slide, rows, x, y, w, h, col_w=None, size=13):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, h)
    t = shape.table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.text = str(val)
            cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.line_spacing = 1.0
            for r in p.runs:
                r.font.size = Pt(size); r.font.name = FONT
                r.font.bold = (ri == 0)
                r.font.color.rgb = WHITE if ri == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = TEAL if ri == 0 else (LIGHT if ri % 2 else RGBColor(0xEC, 0xF4, 0xF4))
    return t


def content_slide(ey, ti):
    s = prs.slides.add_slide(blank); bg(s, LIGHT); eyebrow(s, ey); title(s, ti); return s


def dark_slide():
    s = prs.slides.add_slide(blank); bg(s, DARK); return s


def footer(slide, text):
    tb(slide, Inches(0.9), Inches(6.95), Inches(11.5), Inches(0.3), text, 10, MUTED)


# 1 cover
s = dark_slide()
tb(s, Inches(0.9), Inches(1.6), Inches(11.5), Inches(0.4), "CYBERSECURITY BASICS  \u00b7  OPTION 2", 13, TEAL_L, True)
tb(s, Inches(0.9), Inches(2.2), Inches(11.0), Inches(2.2),
   "Nile Care Hospital\nPatient Appointments Portal", 52, WHITE, True, line=1.05)
tb(s, Inches(0.9), Inches(4.5), Inches(10.5), Inches(1.0),
   "A web application built, attacked in our own lab, and secured before it goes live.", 20, TEAL_L)
tb(s, Inches(0.9), Inches(6.2), Inches(11.5), Inches(0.4),
   "Flask  \u00b7  SQLite  \u00b7  sqlmap  \u00b7  OWASP ZAP  \u00b7  bcrypt", 13, MUTED)

# 2 organization
s = content_slide("1 \u00b7 the organization", "A hospital that needs one portal")
bullets(s, [
    "Category: Health. A mid-size private hospital, five outpatient departments.",
    "The problem: appointments are taken by phone, on paper, with no shared schedule.",
    "The application: patients book and follow their visits; staff manage the whole schedule.",
    "Why it matters: the portal is the first system holding patient data outside the paper archive.",
    "So it gets built, attacked, and hardened before it handles a single real appointment.",
])
footer(s, "Nile Care Hospital \u00b7 Cybersecurity Basics \u00b7 Option 2")

# 3 features
s = content_slide("2 \u00b7 the application", "What the portal does")
table(s, [
    ["Feature", "Page", "What it does"],
    ["Registration", "/register", "Creates a patient account"],
    ["Login / logout", "/login", "Session sign-in for both roles"],
    ["Patient dashboard", "/dashboard", "Only the signed-in patient's visits"],
    ["Staff dashboard", "/dashboard", "Counters and every appointment"],
    ["Booking form", "/book", "Department, doctor, date, slot, reason"],
    ["Appointment detail", "/appointment/<id>", "Full visit record with patient data"],
    ["Doctor search", "/search?q=", "Free-text search over doctors"],
    ["Staff admin", "/admin/users, /admin/appointments", "Accounts and the whole schedule"],
], Inches(0.9), Inches(1.9), Inches(11.5), Inches(4.6), col_w=[2.6, 3.4, 5.5], size=13)
footer(s, "Flask + SQLite \u00b7 10 features \u00b7 3 tables \u00b7 2 roles")

# 4 roles
s = content_slide("3 \u00b7 roles and data", "Two roles, one rule each")
tb(s, Inches(0.9), Inches(1.85), Inches(5.4), Inches(0.4), "Patient", 20, TEAL, True)
bullets(s, ["Own appointments only", "Books and tracks visits", "Never sees another patient's record", "Never reaches the staff area"],
        x=Inches(0.9), y=Inches(2.35), w=Inches(5.2), size=16)
tb(s, Inches(6.9), Inches(1.85), Inches(5.4), Inches(0.4), "Admin (clinic staff)", 20, TEAL, True)
bullets(s, ["Every appointment in the hospital", "Confirms or cancels visits", "Manages accounts", "Reads the audit log"],
        x=Inches(6.9), y=Inches(2.35), w=Inches(5.2), size=16)
mono(s, Inches(0.9), Inches(5.1), Inches(11.5), Inches(1.05),
     "users(id, username, email, phone, password, role)\n"
     "appointments(id, patient_id, doctor, department, appt_date, appt_time, reason, status)\n"
     "doctors(id, name, department, specialty, room)   +  login_attempts, audit_log in the secured build", 11)

# 5 assets
s = content_slide("4 \u00b7 assets", "What we are protecting")
table(s, [
    ["Asset", "Why it matters"],
    ["A1  User accounts", "Identity of every patient and every member of staff"],
    ["A2  Passwords and hashes", "Reuse of a leaked password compromises other systems"],
    ["A3  Sessions and cookies", "Whoever holds a valid cookie is that user"],
    ["A4  The database", "Personal and health data - the most sensitive store"],
    ["A5  Appointment records", "Who is treated, where, and for what"],
    ["A6  The staff area", "Controls the schedule and the account list"],
    ["A7  Forms and user input", "The way into the database"],
    ["A8  Server and configuration", "Version banners, headers, TLS"],
    ["A9  Source code and secret key", "Session forgery if the key leaks"],
    ["A10  Audit trail", "How an incident is reconstructed"],
], Inches(0.9), Inches(1.85), Inches(11.5), Inches(4.9), col_w=[3.4, 8.1], size=13)

# 6 mapping
s = content_slide("5 \u00b7 mapping", "Which asset sits behind which page")
table(s, [
    ["Asset", "Feature / page", "Patient", "Admin"],
    ["Accounts (A1)", "/register, /login, /admin/users", "own account", "all accounts"],
    ["Appointments (A5)", "/dashboard, /appointment/<id>", "own only", "all"],
    ["Staff area (A6)", "/admin/appointments, /admin/audit", "no access", "full access"],
    ["Input forms (A7)", "/register, /book, /search", "use", "use"],
    ["Audit trail (A10)", "/admin/audit", "no access", "read"],
], Inches(0.9), Inches(1.9), Inches(11.5), Inches(2.9), col_w=[2.6, 4.3, 2.3, 2.3], size=13)
tb(s, Inches(0.9), Inches(5.25), Inches(11.5), Inches(1.2),
   "The two rules the whole project turns on: a patient sees only their own appointments, and only staff reach the staff area.\n"
   "The vulnerable build breaks both on purpose.", 16, MUTED)

# 7 attacks possible
s = content_slide("6 \u00b7 threat model", "What could go wrong, asset by asset")
table(s, [
    ["Asset", "Attack", "How it works here"],
    ["A2, A1", "Brute force", "No lockout, no delay: a word list against /login"],
    ["A2", "Weak storage", "Unsalted MD5 falls to a dictionary in seconds"],
    ["A4, A7", "SQL injection", "User input concatenated into SQL reads the whole database"],
    ["A5", "IDOR", "Changing the id in /appointment/<id> shows another patient"],
    ["A6", "Broken access control", "A patient calls a staff route; the server never checks the role"],
    ["A3, A9", "Session hijack / forgery", "Cookie without flags over HTTP; guessable secret key"],
    ["A4", "Stored XSS", "The free-text reason rendered back as raw HTML"],
    ["A6", "CSRF", "A staff browser tricked into posting a status change"],
], Inches(0.9), Inches(1.85), Inches(11.5), Inches(4.4), col_w=[1.7, 3.0, 6.8], size=13)

# 8 attack 1
s = content_slide("7 \u00b7 attack 1", "SQL injection: the database fell in one request")
mono(s, Inches(0.9), Inches(1.85), Inches(11.5), Inches(1.5),
     "$ curl -d \"username=admin' -- &password=whatever\" http://127.0.0.1:5000/login\n"
     "HTTP 302  ->  http://127.0.0.1:5000/dashboard\n\n"
     "The quote closed the string, -- commented out the password check. Signed in as the administrator.", 13)
mono(s, Inches(0.9), Inches(3.5), Inches(11.5), Inches(3.05),
     "$ python3 sqlmap/sqlmap.py -u \"http://127.0.0.1:5000/search?q=cardio\" --dbms=sqlite --dump -T users\n"
     "Database: <current>\nTable: users\n[4 entries]\n"
     "+----+-------------------------+------------------+---------+----------------------------------+\n"
     "| id | email                   | phone            | role    | password                         |\n"
     "+----+-------------------------+------------------+---------+----------------------------------+\n"
     "| 1  | admin@nilecare.example  | +20 100 111 2233 | admin   | ce5dec5f7d5cda41bd625bd6a23bb9aa |\n"
     "| 2  | omar.redwan@example.com | +20 100 000 0002 | patient | 03cd86a8d1aef2e28d9a6ca9161706c8 |\n"
     "| 3  | sara.hassan@example.com | +20 101 555 8899 | patient | 03cd86a8d1aef2e28d9a6ca9161706c8 |\n"
     "+----+-------------------------+------------------+---------+----------------------------------+", 10.5)
footer(s, "Synthetic data only. ZAP rated the login injection High.")

# 9 attack 2
s = content_slide("8 \u00b7 attack 2", "Intercept and modify: one id changed")
mono(s, Inches(0.9), Inches(1.85), Inches(11.5), Inches(2.4),
     "GET /appointment/1 HTTP/1.1                 -> 200 OK   (Omar's own record)\n"
     "GET /appointment/3 HTTP/1.1                 -> 200 OK   Sara Hassan, sara.hassan@example.com,\n"
     "                                                         \"Knee pain after running\"\n\n"
     "POST /admin/appointment/3/status  status=cancelled\n"
     "  as a patient, no CSRF token               -> 302 FOUND   appointment cancelled", 13)
bullets(s, [
    "Requests replayed through OWASP ZAP's request editor, one change at a time.",
    "Same session cookie, only the object id changed: that is an IDOR.",
    "The staff action accepted a patient's session: that is broken access control.",
    "Eight wrong passwords in a row were also accepted with no lockout.",
], y=Inches(4.5), size=16)
footer(s, "Raw request/response pairs kept in evidence/interception/")

# 10 scan before
s = content_slide("9 \u00b7 scan before", "OWASP ZAP on the vulnerable build")
table(s, [
    ["Risk", "Count", "What it found"],
    ["High", "1", "SQL Injection on /login"],
    ["Medium", "22", "No CSRF tokens (4), no CSP (10), clickjacking (7)"],
    ["Low", "27", "Cookie without HttpOnly / SameSite, missing nosniff, version banner"],
    ["Informational", "66", "Auth request identified, fuzzing reflections"],
    ["Total", "116", "One active scan, spider + active, 127.0.0.1:5000"],
], Inches(0.9), Inches(2.0), Inches(11.5), Inches(2.8), col_w=[2.2, 1.4, 7.9], size=14)
tb(s, Inches(0.9), Inches(5.3), Inches(11.5), Inches(1.0),
   "Nikto could not run here (missing Perl module, no root), so ZAP covered both the scan and the intercept.", 15, MUTED)

# 11 mitigations
s = content_slide("10 \u00b7 mitigation", "What changed in the secured build")
table(s, [
    ["Attack", "Mitigation applied"],
    ["SQL injection", "Parameterized queries everywhere; SQL errors never shown"],
    ["Weak passwords", "bcrypt cost 12, per-password salt, password policy"],
    ["Brute force", "5 failures then a 15-minute lockout, every attempt logged"],
    ["IDOR", "Server-side ownership check on every record"],
    ["Broken access control", "@role_required('admin') on every staff route"],
    ["Session hijack / forgery", "HttpOnly + Secure + SameSite, random key per boot"],
    ["XSS", "Auto-escaping, no |safe, strict CSP"],
    ["CSRF", "Per-session token on every state-changing form"],
    ["Sniffing", "HTTPS with a TLS certificate, HSTS"],
    ["Repudiation", "audit_log of logins, lockouts, blocked access"],
], Inches(0.9), Inches(1.85), Inches(11.5), Inches(4.7), col_w=[3.0, 8.5], size=13)

# 12 after
s = content_slide("11 \u00b7 scan after", "The same scan, on the secured build")
table(s, [
    ["Risk", "Before", "After"],
    ["High", "1", "0"],
    ["Medium", "22", "1  (reviewed false positive)"],
    ["Low", "27", "9  (server version banner)"],
    ["Informational", "66", "29"],
    ["Total", "116", "39"],
], Inches(0.9), Inches(1.9), Inches(5.4), Inches(2.9), col_w=[2.0, 1.6, 1.8], size=14)
table(s, [
    ["Attack", "Result on the secured build"],
    ["Login injection", "401 invalid credentials"],
    ["sqlmap on /search", "not injectable"],
    ["IDOR /appointment/3", "403 another patient's record"],
    ["Staff page as patient", "403"],
    ["POST without CSRF", "400"],
    ["6th wrong password", "429 locked"],
], Inches(6.7), Inches(1.9), Inches(5.7), Inches(2.9), col_w=[2.6, 3.1], size=13)
tb(s, Inches(0.9), Inches(5.3), Inches(11.5), Inches(1.2),
   "Same tool, same policy, fresh session. The difference between the two reports is the deliverable, not our opinion.", 16, MUTED)

# 13 evidence
s = content_slide("12 \u00b7 evidence", "Everything is in the repository")
bullets(s, [
    "Source code: github.com/mrrdwan370-a11y/nile-care-hospital-portal (public, both builds).",
    "vulnerable/ and secured/: the two applications, side by side, with a README that maps every rubric point.",
    "evidence/sqlmap/: the injection and the dumped table.",
    "evidence/scanner/: ZAP reports before and after, HTML and JSON.",
    "evidence/interception/: raw requests and responses from the intercept-and-modify test.",
    "recording/: the recorded practical part (MP4) - the team uploads it to the shared drive.",
], y=Inches(1.95), size=17)
footer(s, "No real names, emails or phone numbers anywhere: the lab data is synthetic")

# 14 close
s = dark_slide()
tb(s, Inches(0.9), Inches(2.0), Inches(11.0), Inches(1.2), "What we take away", 40, WHITE, True)
tb(s, Inches(0.9), Inches(3.2), Inches(10.6), Inches(2.6),
   "Build it, attack it, fix it, prove it - in that order.\n\n"
   "Access control lives on the server. Passwords deserve bcrypt. A scan before and after is the evidence.\n\n"
   "The team still has to upload the recording, present the journey, and decide on a real deployment.",
   20, TEAL_L, line=1.3)

out = "docs/Cybersecurity Project - Presentation.pptx"
prs.save(out)
print("slides", len(prs.slides.__iter__.__self__._sldIdLst), "->", out)
