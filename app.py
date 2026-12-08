
import os
import uuid
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, send_from_directory, abort
)
from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)
from werkzeug.utils import secure_filename

from database import get_db, init_db
from auth import hash_password, verify_password


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY", "change-this-secret-before-deployment"
)

app.config["UPLOAD_FOLDER"] = os.environ.get(
    "UPLOAD_FOLDER", "/data/uploads"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


# ---------------- USER AUTHENTICATION ----------------

class User(UserMixin):

    def __init__(self, row):
        self.id = row["id"]
        self.username = row["username"]
        self.role = row["role"]
        self.employee_id = row["employee_id"]


@login_manager.user_loader
def load_user(user_id):
    db = get_db()

    user = db.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    db.close()

    return User(user) if user else None


def admin_required(function):
    @wraps(function)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)

        return function(*args, **kwargs)

    return wrapper


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ---------------- LOGIN AND LOGOUT ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    error = None

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        db.close()

        if user and verify_password(password, user["password_hash"]):
            login_user(User(user))
            return redirect(url_for("dashboard"))

        error = "Invalid username or password."

    return render_template("login.html", error=error)


@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(url_for("login"))


# ---------------- DASHBOARD ----------------

@app.route("/")
@login_required
def dashboard():

    db = get_db()

    total_employees = db.execute(
        "SELECT COUNT(*) FROM employees"
    ).fetchone()[0]

    today = date.today().isoformat()

    present_today = db.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE attendance_date = ?
        AND status = 'Present'
        """,
        (today,)
    ).fetchone()[0]

    if current_user.role == "admin":

        pending_tasks = db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE status != 'Completed'
            """
        ).fetchone()[0]

    else:

        pending_tasks = db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE employee_id = ?
            AND status != 'Completed'
            """,
            (current_user.employee_id,)
        ).fetchone()[0]

    db.close()

    return render_template(
        "dashboard.html",
        total_employees=total_employees,
        present_today=present_today,
        pending_tasks=pending_tasks
    )


# ---------------- EMPLOYEE MANAGEMENT ----------------

@app.route("/employees")
@login_required
def employees():

    db = get_db()

    employee_list = db.execute(
        """
        SELECT *
        FROM employees
        ORDER BY id DESC
        """
    ).fetchall()

    db.close()

    return render_template(
        "employees.html",
        employees=employee_list
    )


@app.route("/employees/add", methods=["POST"])
@admin_required
def add_employee():

    name = request.form.get("name", "").strip()
    role = request.form.get("role", "").strip()
    email = request.form.get("email", "").strip()
    department = request.form.get("department", "").strip()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not all([name, role, username, password]):
        abort(400, "Required employee details are missing.")

    if len(password) < 12:
        abort(400, "Password must contain at least 12 characters.")

    profile_picture = None
    picture = request.files.get("profile_picture")

    if picture and picture.filename:

        if not allowed_file(picture.filename):
            abort(400, "Unsupported profile picture format.")

        extension = secure_filename(picture.filename).rsplit(".", 1)[1].lower()
        profile_picture = f"{uuid.uuid4().hex}.{extension}"

        picture.save(
            os.path.join(app.config["UPLOAD_FOLDER"], profile_picture)
        )

    db = get_db()

    try:

        cursor = db.execute(
            """
            INSERT INTO employees
            (name, role, profile_picture, email, department)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, role, profile_picture, email, department)
        )

        employee_id = cursor.lastrowid

        db.execute(
            """
            INSERT INTO users
            (username, password_hash, role, employee_id)
            VALUES (?, ?, 'employee', ?)
            """,
            (username, hash_password(password), employee_id)
        )

        db.commit()

    except Exception:

        db.rollback()

        if profile_picture:
            path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                profile_picture
            )

            if os.path.exists(path):
                os.remove(path)

        abort(400, "Could not create employee. Check whether username already exists.")

    finally:
        db.close()

    return redirect(url_for("employees"))


@app.route("/uploads/<filename>")
@login_required
def uploaded_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# ---------------- ATTENDANCE ----------------

@app.route("/attendance")
@login_required
def attendance():

    db = get_db()

    today = date.today().isoformat()

    if current_user.role == "admin":

        employee_list = db.execute(
            "SELECT * FROM employees ORDER BY name"
        ).fetchall()

        records = db.execute(
            """
            SELECT attendance.*,
                   employees.name AS employee_name
            FROM attendance
            JOIN employees
                ON attendance.employee_id = employees.id
            ORDER BY attendance.attendance_date DESC
            """
        ).fetchall()

        today_record = None

    else:

        employee_list = []

        records = db.execute(
            """
            SELECT attendance.*,
                   employees.name AS employee_name
            FROM attendance
            JOIN employees
                ON attendance.employee_id = employees.id
            WHERE attendance.employee_id = ?
            ORDER BY attendance.attendance_date DESC
            """,
            (current_user.employee_id,)
        ).fetchall()

        today_record = db.execute(
            """
            SELECT *
            FROM attendance
            WHERE employee_id = ?
            AND attendance_date = ?
            """,
            (current_user.employee_id, today)
        ).fetchone()

    db.close()

    return render_template(
        "attendance.html",
        employees=employee_list,
        records=records,
        today_record=today_record
    )


@app.route("/attendance/check-in", methods=["POST"])
@login_required
def check_in():

    if current_user.role != "employee" or not current_user.employee_id:
        abort(403)

    db = get_db()

    today = date.today().isoformat()
    current_time = datetime.now().strftime("%H:%M:%S")

    existing = db.execute(
        """
        SELECT * FROM attendance
        WHERE employee_id = ?
        AND attendance_date = ?
        """,
        (current_user.employee_id, today)
    ).fetchone()

    if existing and existing["check_in"]:
        db.close()
        abort(400, "You have already checked in today.")

    db.execute(
        """
        INSERT INTO attendance
        (employee_id, attendance_date, check_in, status)
        VALUES (?, ?, ?, 'Present')
        ON CONFLICT(employee_id, attendance_date)
        DO UPDATE SET
            check_in = excluded.check_in,
            status = 'Present'
        """,
        (current_user.employee_id, today, current_time)
    )

    db.commit()
    db.close()

    return redirect(url_for("attendance"))


@app.route("/attendance/check-out", methods=["POST"])
@login_required
def check_out():

    if current_user.role != "employee" or not current_user.employee_id:
        abort(403)

    db = get_db()

    today = date.today().isoformat()
    current_time = datetime.now().strftime("%H:%M:%S")

    record = db.execute(
        """
        SELECT * FROM attendance
        WHERE employee_id = ?
        AND attendance_date = ?
        """,
        (current_user.employee_id, today)
    ).fetchone()

    if not record or not record["check_in"]:
        db.close()
        abort(400, "Please check in before checking out.")

    if record["check_out"]:
        db.close()
        abort(400, "You have already checked out today.")

    db.execute(
        """
        UPDATE attendance
        SET check_out = ?
        WHERE employee_id = ?
        AND attendance_date = ?
        """,
        (current_time, current_user.employee_id, today)
    )

    db.commit()
    db.close()

    return redirect(url_for("attendance"))


@app.route("/attendance/mark", methods=["POST"])
@admin_required
def mark_attendance():

    employee_id = request.form.get("employee_id", type=int)
    attendance_date = request.form.get("attendance_date")
    status = request.form.get("status")

    if not employee_id or not attendance_date:
        abort(400, "Employee and date are required.")

    if status not in ["Present", "Absent", "Leave"]:
        abort(400, "Invalid attendance status.")

    db = get_db()

    db.execute(
        """
        INSERT INTO attendance
        (employee_id, attendance_date, status, marked_by)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(employee_id, attendance_date)
        DO UPDATE SET
            status = excluded.status,
            marked_by = excluded.marked_by
        """,
        (employee_id, attendance_date, status, current_user.id)
    )

    db.commit()
    db.close()

    return redirect(url_for("attendance"))


# ---------------- TASK MANAGEMENT ----------------

@app.route("/tasks")
@login_required
def tasks():

    db = get_db()

    employee_list = []

    if current_user.role == "admin":

        employee_list = db.execute(
            "SELECT * FROM employees ORDER BY name"
        ).fetchall()

        task_list = db.execute(
            """
            SELECT tasks.*,
                   employees.name AS employee_name
            FROM tasks
            JOIN employees
                ON tasks.employee_id = employees.id
            ORDER BY tasks.id DESC
            """
        ).fetchall()

    else:

        task_list = db.execute(
            """
            SELECT tasks.*,
                   employees.name AS employee_name
            FROM tasks
            JOIN employees
                ON tasks.employee_id = employees.id
            WHERE tasks.employee_id = ?
            ORDER BY tasks.id DESC
            """,
            (current_user.employee_id,)
        ).fetchall()

    db.close()

    return render_template(
        "tasks.html",
        employees=employee_list,
        tasks=task_list
    )


@app.route("/tasks/add", methods=["POST"])
@admin_required
def add_task():

    employee_id = request.form.get("employee_id", type=int)
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    due_date = request.form.get("due_date") or None

    if not employee_id or not title:
        abort(400, "Employee and task title are required.")

    db = get_db()

    db.execute(
        """
        INSERT INTO tasks
        (employee_id, title, description, status, assigned_at, due_date)
        VALUES (?, ?, ?, 'Pending', ?, ?)
        """,
        (
            employee_id,
            title,
            description,
            datetime.now().isoformat(timespec="seconds"),
            due_date
        )
    )

    db.commit()
    db.close()

    return redirect(url_for("tasks"))


@app.route("/tasks/<int:task_id>/update", methods=["POST"])
@login_required
def update_task(task_id):

    status = request.form.get("status")

    if status not in ["Pending", "In Progress", "Completed"]:
        abort(400, "Invalid task status.")

    db = get_db()

    task = db.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if not task:
        db.close()
        abort(404)

    if (
        current_user.role != "admin"
        and task["employee_id"] != current_user.employee_id
    ):
        db.close()
        abort(403)

    db.execute(
        "UPDATE tasks SET status = ? WHERE id = ?",
        (status, task_id)
    )

    db.commit()
    db.close()

    return redirect(url_for("tasks"))


# ---------------- APPLICATION START ----------------

if __name__ == "__main__":

    init_db()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080))
    )
