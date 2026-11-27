import mimetypes
import os
import re
import sqlite3
from datetime import date


def secure_filename(filename):
    """Sanitize a filename using a small, dependency-free implementation."""
    filename = os.path.basename(str(filename)).strip()
    filename = filename.encode("ascii", "ignore").decode("ascii")
    filename = re.sub(r"[^A-Za-z0-9_.-]+", "_", filename)
    filename = filename.strip("._")
    return filename or "upload"


DB_PATH = "lab11_exercises.db"
UPLOAD_DIR = os.path.join("static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_tables():
    with get_conn() as conn:
        cur = conn.cursor()

        # 1. Course Enrollment Tracker tables
        cur.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL UNIQUE
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                enrolled_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(student_id, course_id),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            )
        """)

        # 2. Attendance Recording System table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                record_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
                UNIQUE(student_id, record_date),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            )
        """)

        # 3. Profile Management table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                image_filename TEXT
            )
        """)

        conn.commit()


# ==========================================
# EXERCISE 1: COURSE ENROLLMENT TRACKER
# ==========================================
def seed_enrollment_data():
    students_data = [
        ("Anna Reyes",), ("Carlos Dela Cruz",), ("Mika Santos",),
        ("Liam Mendoza",), ("Sofia Navarro",), ("Noah Bautista",),
        ("Chloe Villanueva",), ("Ethan Ramos",), ("Hannah Flores",),
        ("Gabriel Torres",), ("Ella Castillo",)
    ]

    courses_data = [
        ("ECE101", "Fundamentals of Electronic Circuits"),
        ("ECE202", "Signals and Systems"),
        ("ECE303", "Microprocessors and Microcontrollers"),
        ("MATH101", "Engineering Calculus"),
        ("COMP101", "Database Systems and SQL"),
        ("PHYS102", "Electromagnetism")
    ]

    enrollments_data = [
        (1, 1), (1, 4), (1, 5),
        (2, 1), (2, 2), (2, 4),
        (3, 4), (3, 5),
        (4, 1), (4, 3), (4, 5),
        (5, 2), (5, 6),
        (6, 1), (6, 5),
        (7, 3), (7, 4),
        (8, 2), (8, 5)
    ]

    with get_conn() as conn:
        cur = conn.cursor()
        cur.executemany("INSERT OR IGNORE INTO students (full_name) VALUES (?)", students_data)
        cur.executemany("INSERT OR IGNORE INTO courses (course_code, title) VALUES (?, ?)", courses_data)
        cur.executemany("INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)", enrollments_data)
        conn.commit()


def add_student_cli():
    full_name = input("Enter student full name: ").strip()
    if not full_name:
        print("Full name cannot be empty.")
        return

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM students WHERE full_name = ?", (full_name,))
        if cur.fetchone():
            print(f"Warning: Student '{full_name}' already exists.")
            return
        cur.execute("INSERT INTO students (full_name) VALUES (?)", (full_name,))
        conn.commit()
        print(f"Student '{full_name}' added with ID {cur.lastrowid}.")


def show_courses():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, course_code, title FROM courses ORDER BY id")
        print("\nPredefined Courses:")
        for cid, code, title in cur.fetchall():
            print(f"  [{cid}] {code} - {title}")


def enroll_student_cli():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, full_name FROM students ORDER BY id")
        print("\nStudents:")
        for sid, name in cur.fetchall():
            print(f"  [{sid}] {name}")

    show_courses()

    try:
        student_id = int(input("Enter Student ID: ").strip())
        course_ids = [
            int(x.strip()) for x in input("Enter Course ID(s) separated by comma: ").split(",") if x.strip()
        ]
    except ValueError:
        print("Invalid numeric input.")
        return

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT full_name FROM students WHERE id = ?", (student_id,))
        student = cur.fetchone()
        if not student:
            print(f"Student ID {student_id} not found.")
            return

        for cid in course_ids:
            cur.execute("SELECT course_code FROM courses WHERE id = ?", (cid,))
            course = cur.fetchone()
            if not course:
                print(f"Warning: Course ID {cid} does not exist.")
                continue

            cur.execute("SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?", (student_id, cid))
            if cur.fetchone():
                print(f"Warning: '{student[0]}' is already enrolled in '{course[0]}'.")
                continue

            cur.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", (student_id, cid))
            print(f"Enrolled '{student[0]}' in '{course[0]}'.")
        conn.commit()


def list_courses_by_student(student_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.full_name, c.course_code, c.title
            FROM enrollments e
            JOIN students s ON e.student_id = s.id
            JOIN courses c ON e.course_id = c.id
            WHERE s.id = ?
            ORDER BY c.course_code
        """, (student_id,))
        rows = cur.fetchall()
        print(f"\nCourses for Student ID {student_id}:")
        for name, code, title in rows:
            print(f"  - {code}: {title} ({name})")


def list_students_by_course(course_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT c.course_code, c.title, s.id, s.full_name
            FROM enrollments e
            JOIN students s ON e.student_id = s.id
            JOIN courses c ON e.course_id = c.id
            WHERE c.id = ?
            ORDER BY s.full_name
        """, (course_id,))
        rows = cur.fetchall()
        print(f"\nStudents in Course ID {course_id}:")
        for code, title, sid, name in rows:
            print(f"  - [{sid}] {name} ({code} - {title})")


# ==========================================
# EXERCISE 2: ATTENDANCE RECORDING SYSTEM
# ==========================================
def find_student(cur, identifier):
    identifier = identifier.strip()
    if identifier.isdigit():
        cur.execute("SELECT id, full_name FROM students WHERE id = ?", (int(identifier),))
    else:
        cur.execute("SELECT id, full_name FROM students WHERE LOWER(full_name) = LOWER(?)", (identifier,))
    return cur.fetchone()


def mark_attendance_cli():
    identifier = input("Enter student name or ID: ").strip()
    raw_date = input("Enter date (YYYY-MM-DD, blank for today): ").strip()
    target_date = raw_date if raw_date else date.today().isoformat()
    status = input("Enter status (Present / Absent): ").strip().capitalize()

    if status not in ("Present", "Absent"):
        print("Status must be 'Present' or 'Absent'.")
        return

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DATE(?)", (target_date,))
        valid_date = cur.fetchone()[0]
        if not valid_date:
            print("Invalid date format.")
            return

        student = find_student(cur, identifier)
        if not student:
            print(f"Student '{identifier}' not found.")
            return

        student_id, full_name = student
        cur.execute("""
            INSERT INTO attendance (student_id, record_date, status)
            VALUES (?, DATE(?), ?)
            ON CONFLICT(student_id, record_date)
            DO UPDATE SET status = excluded.status
        """, (student_id, valid_date, status))
        conn.commit()
        print(f"Attendance marked: {full_name} | {valid_date} | {status}")


def filter_attendance_by_date(target_date):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.full_name, DATE(a.record_date), a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE DATE(a.record_date) = DATE(?)
            ORDER BY s.full_name
        """, (target_date,))
        rows = cur.fetchall()
        print(f"\nAttendance on {target_date}:")
        for sid, name, dt, status in rows:
            print(f"  [{sid}] {name} - {status} ({dt})")


def filter_attendance_by_student(identifier):
    with get_conn() as conn:
        cur = conn.cursor()
        student = find_student(cur, identifier)
        if not student:
            print(f"Student '{identifier}' not found.")
            return
        student_id, full_name = student
        cur.execute("""
            SELECT DATE(record_date), status
            FROM attendance
            WHERE student_id = ?
            ORDER BY DATE(record_date) DESC
        """, (student_id,))
        rows = cur.fetchall()
        print(f"\nAttendance records for {full_name}:")
        for dt, status in rows:
            print(f"  {dt}: {status}")


# ==========================================
# EXERCISE 3: PROFILE MANAGEMENT WITH UPLOAD
# ==========================================
ALLOWED_EXTS = {".jpg", ".jpeg", ".png"}
ALLOWED_MIMES = {"image/jpeg", "image/png"}


def is_valid_image(file_path):
    if not os.path.isfile(file_path):
        return False, "File not found."

    ext = os.path.splitext(file_path)[1].lower()
    if ext not in ALLOWED_EXTS:
        return False, "Only .jpg, .jpeg, and .png files are allowed."

    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type not in ALLOWED_MIMES:
        return False, "Invalid image MIME type."

    with open(file_path, "rb") as f:
        header = f.read(8)
    valid_sig = header.startswith(b"\xff\xd8") or header.startswith(b"\x89PNG\r\n\x1a\n")
    if not valid_sig:
        return False, "Invalid JPEG or PNG file header."

    return True, "OK"


def ensure_profile(user_id, username="user1", display_name="Student User"):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, username, display_name, image_filename FROM user_profiles WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            cur.execute("""
                INSERT OR IGNORE INTO user_profiles (id, username, display_name, image_filename)
                VALUES (?, ?, ?, NULL)
            """, (user_id, username, display_name))
            conn.commit()
            cur.execute("SELECT id, username, display_name, image_filename FROM user_profiles WHERE id = ?", (user_id,))
            row = cur.fetchone()
        return row


def update_profile(current_user_id, display_name, upload_path=None):
    ensure_profile(current_user_id)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT display_name, image_filename FROM user_profiles WHERE id = ?", (current_user_id,))
        old_name, old_image = cur.fetchone()

        new_name = display_name.strip() if display_name and display_name.strip() else old_name
        new_image = old_image

        if upload_path:
            ok, msg = is_valid_image(upload_path)
            if not ok:
                return {"flash": f"Upload error: {msg}", "html": None}

            safe_name = secure_filename(os.path.basename(upload_path))
            new_image = f"user_{current_user_id}_{safe_name}"
            target_path = os.path.join(UPLOAD_DIR, new_image)

            with open(upload_path, "rb") as src, open(target_path, "wb") as dst:
                dst.write(src.read())

        cur.execute("""
            UPDATE user_profiles
            SET display_name = ?, image_filename = ?
            WHERE id = ?
        """, (new_name, new_image, current_user_id))
        conn.commit()

        img_html = (
            f'<img src="{{{{ url_for(\'static\', filename=\'uploads/{new_image}\') }}}}" alt="Profile Picture">'
            if new_image else "<p>No profile picture uploaded.</p>"
        )
        dashboard_html = f"""
        <div class="dashboard-profile">
            <h2>{new_name}</h2>
            {img_html}
        </div>
        """
        return {"flash": "Profile updated successfully.", "html": dashboard_html}


init_tables()
seed_enrollment_data()
print("Ready: lab11_exercises.db initialized and seeded.")

# --- Sample Test Run for Section F ---
list_courses_by_student(1)
list_students_by_course(5)

with get_conn() as conn:
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO attendance (student_id, record_date, status) VALUES (?, DATE(?), ?)", (1, "2026-11-28", "Present"))
    cur.execute("INSERT OR IGNORE INTO attendance (student_id, record_date, status) VALUES (?, DATE(?), ?)", (2, "2026-11-28", "Absent"))
    conn.commit()

filter_attendance_by_date("2026-11-28")
filter_attendance_by_student("Anna Reyes")

minion_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Minion.png")
profile_res = update_profile(1, "Roel Jr. Jerusalem", minion_path)
print("\nFlash:", profile_res["flash"])
if profile_res["html"]:
    print("Dashboard HTML:\n" + profile_res["html"])