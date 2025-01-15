import json
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "sem3-branch-isolated-feedback-portal-secret"
DB_NAME = "feedback.db"

PRINCIPAL_ID_CODE = "PRIN-2025-101"
PRINCIPAL_AUTH_NAME = "Principal"

BRANCH_LABELS = {
    "AR": "Architecture (B.Arch)",
    "Civil": "Civil Engineering",
    "Comps": "Computer Engineering",
    "Extc": "Electronics & Telecommunication (EXTC)",
    "Mech": "Mechanical Engineering",
    "MMS": "Master of Management Studies (MMS)",
    "MBA": "Master of Business Administration (MBA)",
}

BRANCH_YEARS = {
    "AR": ["Year 1", "Year 2", "Year 3", "Year 4"],
    "Civil": ["Year 1", "Year 2", "Year 3", "Year 4"],
    "Comps": ["Year 1", "Year 2", "Year 3", "Year 4"],
    "Extc": ["Year 1", "Year 2", "Year 3", "Year 4"],
    "Mech": ["Year 1", "Year 2", "Year 3", "Year 4"],
    "MMS": ["Year 1", "Year 2"],
    "MBA": ["Year 1", "Year 2"],
}

CURRICULUM = {
    ("AR", "Year 1"): [
        "Architectural Design-I",
        "Building Construction & Materials-I",
        "Architectural Graphics & Drawing",
        "History of Architecture-I",
        "Workshop & Model Making",
    ],
    ("AR", "Year 2"): [
        "Architectural Design-II",
        "Structural Design & Systems-I",
        "Climatology & Environmental Studies",
        "Building Services (Water & Sanitation)",
        "Computer Applications in Architecture",
    ],
    ("AR", "Year 3"): [
        "Architectural Design-III",
        "Working Drawings & Detailing",
        "Landscape Architecture",
        "Interior Design & Acoustics",
        "Specification & Estimation",
    ],
    ("AR", "Year 4"): [
        "Urban Design & Town Planning",
        "Professional Practice & Ethics",
        "Sustainable & Green Architecture",
        "Advanced Building Construction",
        "Architectural Thesis Preparation",
    ],
    ("Civil", "Year 1"): [
        "Engineering Mathematics-I",
        "Engineering Chemistry",
        "Engineering Mechanics",
        "Basic Civil Engineering",
        "Engineering Drawing",
    ],
    ("Civil", "Year 2"): [
        "Engineering Mathematics-III (M3)",
        "Surveying",
        "Mechanics of Solids",
        "Building Materials & Construction",
        "Fluid Mechanics-I",
    ],
    ("Civil", "Year 3"): [
        "Structural Analysis",
        "Geotechnical Engineering",
        "Transportation Engineering",
        "Environmental Engineering",
        "Concrete Technology",
    ],
    ("Civil", "Year 4"): [
        "Design of Reinforced Concrete Structures",
        "Water Resources Engineering",
        "Construction Management",
        "Quantity Survey & Valuation",
        "Project Stage-I",
    ],
    ("Comps", "Year 1"): [
        "Engineering Mathematics-I",
        "Engineering Physics",
        "Basic Electrical Engineering",
        "Programming in C",
        "Engineering Graphics",
    ],
    ("Comps", "Year 2"): [
        "Engineering Mathematics-III (M3)",
        "Data Structures & Algorithms",
        "Database Management Systems",
        "Digital Logic & Computer Architecture",
        "Discrete Structures",
    ],
    ("Comps", "Year 3"): [
        "Operating Systems",
        "Computer Networks",
        "Software Engineering",
        "Design & Analysis of Algorithms",
        "Theory of Computation",
    ],
    ("Comps", "Year 4"): [
        "Machine Learning",
        "Cloud Computing",
        "Information & Cyber Security",
        "Distributed Systems",
        "Project Stage-I",
    ],
    ("Extc", "Year 1"): [
        "Engineering Mathematics-I",
        "Engineering Chemistry",
        "Basic Electronics Engineering",
        "Engineering Mechanics",
        "C Programming",
    ],
    ("Extc", "Year 2"): [
        "Engineering Mathematics-III (M3)",
        "Electronic Devices & Circuits",
        "Digital System Design",
        "Signals & Systems",
        "Network Theory",
    ],
    ("Extc", "Year 3"): [
        "Analog & Digital Communication",
        "Microcontrollers & Embedded Systems",
        "Electromagnetic Wave Theory",
        "Digital Signal Processing",
        "Control Systems",
    ],
    ("Extc", "Year 4"): [
        "VLSI Design",
        "Wireless & Mobile Communication",
        "Optical Fiber Communication",
        "Microwave Engineering",
        "Project Stage-I",
    ],
    ("Mech", "Year 1"): [
        "Engineering Mathematics-I",
        "Engineering Physics",
        "Engineering Mechanics",
        "Basic Workshop Practice",
        "Engineering Graphics",
    ],
    ("Mech", "Year 2"): [
        "Engineering Mathematics-III (M3)",
        "Thermodynamics",
        "Strength of Materials",
        "Fluid Mechanics",
        "Production Processes",
    ],
    ("Mech", "Year 3"): [
        "Theory of Machines",
        "Heat & Mass Transfer",
        "Machine Design-I",
        "Metrology & Quality Control",
        "Internal Combustion Engines",
    ],
    ("Mech", "Year 4"): [
        "Refrigeration & Air Conditioning",
        "Finite Element Analysis",
        "CAD/CAM & Automation",
        "Industrial Engineering",
        "Project Stage-I",
    ],
    ("MMS", "Year 1"): [
        "Perspective Management",
        "Financial Accounting",
        "Managerial Economics",
        "Organizational Behavior",
        "Marketing Management",
        "Operations & Supply Chain Management",
    ],
    ("MMS", "Year 2"): [
        "Strategic Management",
        "Business Analytics & Decision Modeling",
        "Corporate Finance",
        "Human Resource Management",
        "Entrepreneurship & Innovation",
    ],
    ("MBA", "Year 1"): [
        "Principles & Practices of Management",
        "Accounting for Managers",
        "Quantitative Techniques for Business",
        "Business Communication",
        "Managerial Economics",
        "Marketing & Consumer Behavior",
    ],
    ("MBA", "Year 2"): [
        "Strategic Management & Corporate Governance",
        "Financial Markets & Institutions",
        "Talent Acquisition & HR Strategy",
        "Digital Marketing & Brand Management",
        "Business Research Methods",
    ],
}

DEFAULT_SHORT_QUESTIONS = [
    "Teaching Methodology & Lecture Delivery",
    "Concept Clarity & Doubt Resolution",
    "Practical / Case-Study / Lab Relevance",
]

DEFAULT_LONG_QUESTIONS = [
    "1. Syllabus coverage and structured organization of lectures",
    "2. Clarity in explaining core theoretical concepts",
    "3. Use of practical examples, case studies, and problem solving",
    "4. Pacing of lectures and effective class time management",
    "5. Responsiveness to student doubts and classroom interaction",
    "6. Alignment between lab/studio/case sessions and theory topics",
    "7. Quality of notes, assignments, and reference material shared",
    "8. Fairness and timely feedback on internal tests and assignments",
    "9. Punctuality and regularity in conducting scheduled sessions",
    "10. Overall learning value and confidence gained in this subject",
]

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                roll_no TEXT NOT NULL,
                branch TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(roll_no, branch, academic_year)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                faculty_name TEXT NOT NULL,
                department TEXT NOT NULL,
                access_level TEXT NOT NULL DEFAULT 'faculty',
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback_forms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                form_type TEXT NOT NULL,
                target_branch TEXT NOT NULL DEFAULT 'ALL',
                target_year TEXT NOT NULL DEFAULT 'ALL',
                questions_json TEXT NOT NULL,
                require_review INTEGER NOT NULL DEFAULT 1,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                student_name TEXT NOT NULL,
                roll_no TEXT NOT NULL,
                branch TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                form_id INTEGER NOT NULL,
                form_title TEXT NOT NULL,
                form_type TEXT NOT NULL,
                subject TEXT NOT NULL,
                avg_rating REAL NOT NULL,
                answers_json TEXT NOT NULL,
                is_anonymous INTEGER NOT NULL DEFAULT 0,
                comments TEXT,
                submitted_at TEXT NOT NULL,
                UNIQUE(student_id, form_id, subject),
                FOREIGN KEY(student_id) REFERENCES students(id),
                FOREIGN KEY(form_id) REFERENCES feedback_forms(id)
            )
        """)

        if not conn.execute("SELECT id FROM admins WHERE username = ?", ("principal",)).fetchone():
            conn.execute(
                """
                INSERT INTO admins (faculty_name, department, access_level, username, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("Principal", "ALL", "principal", "principal", generate_password_hash("principal123"), "2025-01-15 09:30"),
            )

        if not conn.execute("SELECT id FROM admins WHERE username = ?", ("admin",)).fetchone():
            conn.execute(
                """
                INSERT INTO admins (faculty_name, department, access_level, username, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("Administrative Office", "ALL", "principal", "admin", generate_password_hash("admin123"), "2025-01-15 09:35"),
            )

        if not conn.execute("SELECT id FROM admins WHERE username = ?", ("prof.comps",)).fetchone():
            conn.execute(
                """
                INSERT INTO admins (faculty_name, department, access_level, username, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("Prof. R. Deshmukh (Comps)", "Comps", "faculty", "prof.comps", generate_password_hash("comps123"), "2025-01-15 09:40"),
            )

        form_count = conn.execute("SELECT COUNT(*) FROM feedback_forms").fetchone()[0]
        if form_count == 0:
            conn.execute(
                """
                INSERT INTO feedback_forms (
                    title, form_type, target_branch, target_year, questions_json,
                    require_review, is_active, created_by, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Quick Course Feedback (Short Form)",
                    "Short",
                    "ALL",
                    "ALL",
                    json.dumps(DEFAULT_SHORT_QUESTIONS),
                    0,
                    1,
                    "Principal",
                    "2025-01-15 10:00",
                ),
            )
            conn.execute(
                """
                INSERT INTO feedback_forms (
                    title, form_type, target_branch, target_year, questions_json,
                    require_review, is_active, created_by, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Detailed Course Evaluation (Long Form)",
                    "Long",
                    "ALL",
                    "ALL",
                    json.dumps(DEFAULT_LONG_QUESTIONS),
                    1,
                    1,
                    "Principal",
                    "2025-01-15 10:05",
                ),
            )

init_db()

def get_applicable_forms(conn, branch, academic_year):
    rows = conn.execute(
        """
        SELECT * FROM feedback_forms
        WHERE is_active = 1
          AND (target_branch = 'ALL' OR target_branch = ?)
          AND (target_year = 'ALL' OR target_year = ?)
        ORDER BY CASE form_type WHEN 'Short' THEN 1 ELSE 2 END, id ASC
        """,
        (branch, academic_year),
    ).fetchall()
    forms = []
    for r in rows:
        item = dict(r)
        item["questions"] = json.loads(r["questions_json"])
        forms.append(item)
    return forms

def compute_student_pending(conn, student):
    subjects = CURRICULUM.get((student["branch"], student["academic_year"]), [])
    forms = get_applicable_forms(conn, student["branch"], student["academic_year"])
    submitted_rows = conn.execute(
        "SELECT form_id, subject FROM feedback WHERE student_id = ?",
        (student["id"],),
    ).fetchall()
    completed_pairs = {(r["form_id"], r["subject"]) for r in submitted_rows}

    pending_by_form = []
    total_required = 0
    total_completed = 0

    for form in forms:
        missing_subs = []
        for sub in subjects:
            total_required += 1
            if (form["id"], sub) in completed_pairs:
                total_completed += 1
            else:
                missing_subs.append(sub)
        if missing_subs:
            pending_by_form.append({
                "form_id": form["id"],
                "form_title": form["title"],
                "form_type": form["form_type"],
                "subjects": missing_subs,
            })

    return {
        "subjects": subjects,
        "forms": forms,
        "completed_pairs": completed_pairs,
        "pending_by_form": pending_by_form,
        "total_required": total_required,
        "total_completed": total_completed,
        "total_pending": max(0, total_required - total_completed),
    }

def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "student":
            flash("Please log in with your student account to access the student portal.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def staff_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "staff":
            flash("Faculty or Principal authentication is required to access that portal.", "error")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

def principal_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "staff" or session.get("access_level") != "principal":
            flash("Access Denied: Only the Principal / Administrative Office can perform this action.", "error")
            return redirect(url_for("admin_dashboard"))
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def home():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if session.get("role") == "staff":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        roll_no = request.form.get("roll_no", "").strip().upper()
        branch = request.form.get("branch", "").strip()
        academic_year = request.form.get("academic_year", "").strip()
        password = request.form.get("password", "")

        if branch not in BRANCH_YEARS:
            flash("Please select a valid Branch / Program.", "error")
            return redirect(url_for("register"))

        if academic_year not in BRANCH_YEARS[branch]:
            flash(f"{branch} only supports: {', '.join(BRANCH_YEARS[branch])}.", "error")
            return redirect(url_for("register"))

        if not full_name or not roll_no or len(password) < 4:
            flash("Enter your full name, roll number, and a password (min 4 characters).", "error")
            return redirect(url_for("register"))

        try:
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO students (full_name, roll_no, branch, academic_year, password_hash, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        full_name,
                        roll_no,
                        branch,
                        academic_year,
                        generate_password_hash(password),
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                    ),
                )
            flash(f"Registered Roll No {roll_no} under {branch} ({academic_year}). Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash(f"Roll Number {roll_no} is already registered in {branch} ({academic_year}). Please log in.", "error")
            return redirect(url_for("login"))

    return render_template("register.html", branch_labels=BRANCH_LABELS, branch_years=BRANCH_YEARS)

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        branch = request.form.get("branch", "").strip()
        academic_year = request.form.get("academic_year", "").strip()
        roll_no = request.form.get("roll_no", "").strip().upper()
        password = request.form.get("password", "")

        with get_db() as conn:
            student = conn.execute(
                "SELECT * FROM students WHERE roll_no = ? AND branch = ? AND academic_year = ?",
                (roll_no, branch, academic_year),
            ).fetchone()

        if not student or not check_password_hash(student["password_hash"], password):
            flash("Invalid Branch, Year, Roll Number, or Password.", "error")
            return redirect(url_for("login"))

        session.clear()
        session["role"] = "student"
        session["student_id"] = student["id"]
        session["student_name"] = student["full_name"]
        session["roll_no"] = student["roll_no"]
        session["branch"] = student["branch"]
        session["academic_year"] = student["academic_year"]
        return redirect(url_for("student_dashboard"))

    return render_template("login.html", branch_labels=BRANCH_LABELS, branch_years=BRANCH_YEARS)

@app.route("/student/dashboard", methods=["GET", "POST"])
@student_required
def student_dashboard():
    student_id = session["student_id"]

    with get_db() as conn:
        student = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if not student:
            session.clear()
            return redirect(url_for("login"))

        status_data = compute_student_pending(conn, student)
        forms = status_data["forms"]
        branch_subjects = status_data["subjects"]

        selected_form_id = request.args.get("form_id", type=int)
        if request.method == "POST":
            selected_form_id = request.form.get("form_id", type=int)

        active_form = None
        if forms:
            active_form = next((f for f in forms if f["id"] == selected_form_id), forms[0])

        if request.method == "POST":
            if not active_form:
                flash("Selected feedback form is unavailable.", "error")
                return redirect(url_for("student_dashboard"))

            subject = request.form.get("subject", "").strip()
            is_anonymous = 1 if request.form.get("is_anonymous") == "on" else 0
            comments = request.form.get("comments", "").strip()

            if subject not in branch_subjects:
                flash("Please select a valid subject from your branch section.", "error")
                return redirect(url_for("student_dashboard", form_id=active_form["id"]))

            if active_form["require_review"] and not comments:
                flash("Please write your final review before submitting this detailed evaluation.", "error")
                return redirect(url_for("student_dashboard", form_id=active_form["id"]))

            answers = []
            scores = []
            for idx, q_text in enumerate(active_form["questions"]):
                raw_val = request.form.get(f"q_{idx}", 4)
                val = max(1, min(5, int(raw_val)))
                scores.append(val)
                answers.append({"question": q_text, "rating": val})

            avg_rating = round(sum(scores) / len(scores), 2) if scores else 0.0

            try:
                conn.execute(
                    """
                    INSERT INTO feedback (
                        student_id, student_name, roll_no, branch, academic_year,
                        form_id, form_title, form_type, subject, avg_rating,
                        answers_json, is_anonymous, comments, submitted_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student["id"],
                        student["full_name"],
                        student["roll_no"],
                        student["branch"],
                        student["academic_year"],
                        active_form["id"],
                        active_form["title"],
                        active_form["form_type"],
                        subject,
                        avg_rating,
                        json.dumps(answers),
                        is_anonymous,
                        comments,
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                    ),
                )
                conn.commit()
                flash(f"Submitted '{active_form['title']}' for {subject}.", "success")
            except sqlite3.IntegrityError:
                flash(f"You already submitted '{active_form['title']}' for {subject}.", "error")

            return redirect(url_for("student_dashboard", form_id=active_form["id"]))

        pending_subjects_for_active_form = []
        if active_form:
            pending_subjects_for_active_form = [
                sub for sub in branch_subjects
                if (active_form["id"], sub) not in status_data["completed_pairs"]
            ]

        submitted_rows = conn.execute(
            """
            SELECT form_title, form_type, subject, avg_rating, is_anonymous, submitted_at
            FROM feedback
            WHERE student_id = ?
            ORDER BY id DESC
            """,
            (student_id,),
        ).fetchall()

    return render_template(
        "student_dashboard.html",
        student=student,
        branch_label=BRANCH_LABELS.get(student["branch"], student["branch"]),
        forms=forms,
        active_form=active_form,
        pending_subjects_for_active_form=pending_subjects_for_active_form,
        status_data=status_data,
        submitted_rows=submitted_rows,
    )

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("role") == "staff":
        return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        selected_dept = request.form.get("department", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            staff_user = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()

        if not staff_user or not check_password_hash(staff_user["password_hash"], password):
            flash("Invalid Faculty / Principal Login ID or password.", "error")
            return redirect(url_for("admin_login"))

        if staff_user["access_level"] == "principal":
            if selected_dept != "PRINCIPAL":
                flash("Select 'Principal / Administrative Office' in the Branch/Role menu for Principal credentials.", "error")
                return redirect(url_for("admin_login"))
        else:
            if selected_dept != staff_user["department"]:
                flash(f"Access Denied: Your faculty ID is assigned to the {staff_user['department']} branch section.", "error")
                return redirect(url_for("admin_login"))

        session.clear()
        session["role"] = "staff"
        session["access_level"] = staff_user["access_level"]
        session["department"] = staff_user["department"]
        session["admin_username"] = staff_user["username"]
        session["faculty_name"] = staff_user["faculty_name"]
        session["office_unlocked"] = False
        return redirect(url_for("admin_dashboard"))

    return render_template("admin_login.html", branch_labels=BRANCH_LABELS)

@app.route("/admin")
@staff_required
def admin_dashboard():
    is_principal = session.get("access_level") == "principal"
    staff_dept = session.get("department", "Comps")

    if is_principal:
        selected_branch = request.args.get("branch", "ALL")
        if selected_branch != "ALL" and selected_branch not in BRANCH_YEARS:
            selected_branch = "ALL"
    else:
        selected_branch = staff_dept

    with get_db() as conn:
        if selected_branch != "ALL":
            rows = conn.execute(
                "SELECT * FROM feedback WHERE branch = ? ORDER BY id DESC",
                (selected_branch,),
            ).fetchall()
            summary = conn.execute(
                """
                SELECT branch, academic_year, subject, form_type,
                       COUNT(*) as total_responses,
                       ROUND(AVG(avg_rating), 2) as overall_avg
                FROM feedback
                WHERE branch = ?
                GROUP BY branch, academic_year, subject, form_type
                ORDER BY academic_year, subject, form_type
                """,
                (selected_branch,),
            ).fetchall()
            students = conn.execute(
                "SELECT * FROM students WHERE branch = ? ORDER BY academic_year, roll_no",
                (selected_branch,),
            ).fetchall()
            all_forms_raw = conn.execute(
                """
                SELECT * FROM feedback_forms
                WHERE target_branch = 'ALL' OR target_branch = ?
                ORDER BY id DESC
                """,
                (selected_branch,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM feedback ORDER BY id DESC").fetchall()
            summary = conn.execute(
                """
                SELECT branch, academic_year, subject, form_type,
                       COUNT(*) as total_responses,
                       ROUND(AVG(avg_rating), 2) as overall_avg
                FROM feedback
                GROUP BY branch, academic_year, subject, form_type
                ORDER BY branch, academic_year, subject, form_type
                """
            ).fetchall()
            students = conn.execute(
                "SELECT * FROM students ORDER BY branch, academic_year, roll_no"
            ).fetchall()
            all_forms_raw = conn.execute("SELECT * FROM feedback_forms ORDER BY id DESC").fetchall()

        student_pending_report = []
        total_pending_across_students = 0
        for st in students:
            st_status = compute_student_pending(conn, st)
            total_pending_across_students += st_status["total_pending"]
            student_pending_report.append({
                "student": st,
                "completed": st_status["total_completed"],
                "required": st_status["total_required"],
                "pending_count": st_status["total_pending"],
                "pending_by_form": st_status["pending_by_form"],
            })

        all_forms = []
        for f in all_forms_raw:
            item = dict(f)
            item["question_count"] = len(json.loads(f["questions_json"]))
            all_forms.append(item)

        faculty_list = []
        if is_principal:
            faculty_list = conn.execute(
                "SELECT id, faculty_name, department, access_level, username, created_at FROM admins ORDER BY id ASC"
            ).fetchall()

    return render_template(
        "admin.html",
        is_principal=is_principal,
        staff_dept=staff_dept,
        branch_labels=BRANCH_LABELS,
        branch_years=BRANCH_YEARS,
        selected_branch=selected_branch,
        rows=rows,
        summary=summary,
        student_pending_report=student_pending_report,
        total_pending_across_students=total_pending_across_students,
        all_forms=all_forms,
        faculty_list=faculty_list,
        office_unlocked=bool(session.get("office_unlocked")) if is_principal else False,
        demo_principal_id=PRINCIPAL_ID_CODE,
        demo_principal_name=PRINCIPAL_AUTH_NAME,
    )

@app.route("/admin/unlock-office", methods=["POST"])
@principal_required
def unlock_office():
    entered_id = request.form.get("office_admin_id", "").strip().upper()
    entered_name = request.form.get("office_admin_name", "").strip().lower()

    if entered_id == PRINCIPAL_ID_CODE and entered_name == PRINCIPAL_AUTH_NAME.lower():
        session["office_unlocked"] = True
        flash("Principal / Administrative Office provisioning section unlocked.", "success")
    else:
        flash("Access Denied: Invalid Principal ID Number or Authorized Name.", "error")

    return redirect(url_for("admin_dashboard") + "#office-section")

@app.route("/admin/lock-office", methods=["POST"])
@principal_required
def lock_office():
    session["office_unlocked"] = False
    flash("Principal / Administrative Office provisioning section locked.", "success")
    return redirect(url_for("admin_dashboard") + "#office-section")

@app.route("/admin/forms/create", methods=["POST"])
@staff_required
def create_feedback_form():
    is_principal = session.get("access_level") == "principal"
    staff_dept = session.get("department", "Comps")

    title = request.form.get("title", "").strip()
    form_type = request.form.get("form_type", "Short").strip()
    target_year = request.form.get("target_year", "ALL").strip()
    require_review = 1 if request.form.get("require_review") == "on" else 0
    raw_questions = request.form.get("questions_text", "")

    if is_principal:
        target_branch = request.form.get("target_branch", "ALL").strip()
        if target_branch != "ALL" and target_branch not in BRANCH_YEARS:
            target_branch = "ALL"
    else:
        target_branch = staff_dept

    if form_type not in ("Short", "Long"):
        form_type = "Short"

    questions = [line.strip() for line in raw_questions.splitlines() if line.strip()]
    if not title or len(questions) < 1:
        flash("Provide a form title and at least one evaluation question.", "error")
        return redirect(url_for("admin_dashboard"))

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO feedback_forms (
                title, form_type, target_branch, target_year, questions_json,
                require_review, is_active, created_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                title,
                form_type,
                target_branch,
                target_year,
                json.dumps(questions),
                require_review,
                session.get("faculty_name", "Faculty"),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )

    flash(f"Published '{title}' ({len(questions)} questions) for {target_branch}.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/forms/toggle/<int:form_id>", methods=["POST"])
@staff_required
def toggle_feedback_form(form_id):
    is_principal = session.get("access_level") == "principal"
    staff_dept = session.get("department", "Comps")

    with get_db() as conn:
        row = conn.execute("SELECT is_active, title, target_branch FROM feedback_forms WHERE id = ?", (form_id,)).fetchone()
        if not row:
            return redirect(url_for("admin_dashboard"))
        if not is_principal and row["target_branch"] != staff_dept:
            flash("Access Denied: You can only modify forms belonging to your own branch.", "error")
            return redirect(url_for("admin_dashboard"))
        new_state = 0 if row["is_active"] == 1 else 1
        conn.execute("UPDATE feedback_forms SET is_active = ? WHERE id = ?", (new_state, form_id))
        flash(f"Form '{row['title']}' is now {'Active' if new_state == 1 else 'Paused'}.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/forms/delete/<int:form_id>", methods=["POST"])
@staff_required
def delete_feedback_form(form_id):
    is_principal = session.get("access_level") == "principal"
    staff_dept = session.get("department", "Comps")

    with get_db() as conn:
        row = conn.execute("SELECT target_branch FROM feedback_forms WHERE id = ?", (form_id,)).fetchone()
        if not row:
            return redirect(url_for("admin_dashboard"))
        if not is_principal and row["target_branch"] != staff_dept:
            flash("Access Denied: You can only delete forms created for your own branch.", "error")
            return redirect(url_for("admin_dashboard"))
        conn.execute("DELETE FROM feedback WHERE form_id = ?", (form_id,))
        conn.execute("DELETE FROM feedback_forms WHERE id = ?", (form_id,))
    flash("Feedback form and associated responses deleted.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/create-faculty", methods=["POST"])
@principal_required
def create_faculty():
    if not session.get("office_unlocked"):
        flash("Access Denied: Unlock the Principal / Administrative Office section first.", "error")
        return redirect(url_for("admin_dashboard") + "#office-section")

    faculty_name = request.form.get("faculty_name", "").strip()
    access_level = request.form.get("access_level", "faculty").strip()
    department = request.form.get("department", "Comps").strip()
    username = request.form.get("username", "").strip().lower()
    password = request.form.get("password", "")

    if access_level == "principal":
        department = "ALL"
    else:
        access_level = "faculty"
        if department not in BRANCH_YEARS:
            flash("Select a valid department for this faculty member.", "error")
            return redirect(url_for("admin_dashboard") + "#office-section")

    if not faculty_name or not username or len(password) < 4:
        flash("Provide faculty name, login ID, and a password (min 4 characters).", "error")
        return redirect(url_for("admin_dashboard") + "#office-section")

    try:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO admins (faculty_name, department, access_level, username, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    faculty_name,
                    department,
                    access_level,
                    username,
                    generate_password_hash(password),
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                ),
            )
        scope_label = "Principal / All Branches" if access_level == "principal" else f"{department} Branch Faculty"
        flash(f"Created login ID '{username}' for {faculty_name} ({scope_label}).", "success")
    except sqlite3.IntegrityError:
        flash(f"Login ID '{username}' already exists.", "error")

    return redirect(url_for("admin_dashboard") + "#office-section")

@app.route("/admin/delete/<int:feedback_id>", methods=["POST"])
@staff_required
def delete_feedback(feedback_id):
    is_principal = session.get("access_level") == "principal"
    staff_dept = session.get("department", "Comps")

    with get_db() as conn:
        row = conn.execute("SELECT branch FROM feedback WHERE id = ?", (feedback_id,)).fetchone()
        if not row:
            return redirect(url_for("admin_dashboard"))
        if not is_principal and row["branch"] != staff_dept:
            flash("Access Denied: You can only moderate feedback in your own branch.", "error")
            return redirect(url_for("admin_dashboard"))
        conn.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))
    flash("Feedback entry removed.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/logout")
def logout():
    was_staff = session.get("role") == "staff"
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("admin_login" if was_staff else "login"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)
