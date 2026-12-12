from functools import wraps

from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.secret_key = "change-this-secret-key-for-demo"

init_db()


# ---------- Helpers ----------

def forget_login():
    """Log the user out but keep flash messages (e.g. 'Registration successful')."""
    for key in ("user_id", "full_name", "reg_no", "role"):
        session.pop(key, None)


def login_required(role=None):
    """Protect a route. Optionally restrict it to one role."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You are not allowed to view that page.", "danger")
                return redirect(url_for("home"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ---------- Module 1: Authentication ----------

@app.route("/")
def index():
    """Entry point: opening the site always shows the login page."""
    forget_login()
    return redirect(url_for("login"))


@app.route("/home")
def home():
    """Send each logged-in user to the dashboard that matches their role."""
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("student_dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        reg_no = request.form.get("reg_no", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not full_name or not reg_no or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("register.html")

        conn = get_db()
        exists = conn.execute(
            "SELECT 1 FROM users WHERE email = ? OR LOWER(reg_no) = ?",
            (email, reg_no.lower())).fetchone()
        if exists:
            conn.close()
            flash("Email or registration number is already registered.", "danger")
            return render_template("register.html")

        # Only students can self-register. Admin is seeded in database.py.
        conn.execute(
            "INSERT INTO users (full_name, reg_no, email, password, role) "
            "VALUES (?, ?, ?, ?, 'student')",
            (full_name, reg_no, email, generate_password_hash(password)))
        conn.commit()
        conn.close()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    # Opening or refreshing the login page always starts a fresh login:
    # any old session is dropped instead of jumping to a dashboard.
    if request.method == "GET":
        forget_login()

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()   # reg no OR email
        password = request.form.get("password", "")
        login_as = request.form.get("login_as", "student")        # tab chosen: student / admin
        if login_as not in ("student", "admin"):
            login_as = "student"

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(reg_no) = ?",
            (identifier.lower(), identifier.lower())).fetchone()
        conn.close()

        if user is None:
            if login_as == "student":
                # Not in the database -> student must register first
                flash(f'"{identifier}" is not registered yet. '
                      'Please register your account first.', "unregistered")
            else:
                flash("Invalid admin email or password.", "danger")
        elif user["role"] != login_as:
            flash(f"This is not a {login_as} account. "
                  f"Please use the {user['role'].title()} tab.", "danger")
        elif not check_password_hash(user["password"], password):
            flash("Incorrect password. Please try again.", "danger")
        else:
            session.clear()
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["reg_no"] = user["reg_no"]
            session["role"] = user["role"]
            # student -> student_dashboard, admin -> admin_dashboard
            return redirect(url_for("home"))

        return render_template("login.html", active_tab=login_as,
                               identifier=identifier)

    return render_template("login.html", active_tab="student", identifier="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ---------- Module 2: Complaint Management (student) ----------
# Tables (4 of the 5 allowed): users, categories, complaints, status_history.
# All tables are created from schema.sql by database.init_db().

STATUSES = ["Pending", "In Progress", "Resolved"]


def get_category_names():
    conn = get_db()
    rows = conn.execute(
        "SELECT category_name FROM categories ORDER BY category_id").fetchall()
    conn.close()
    return [r["category_name"] for r in rows]


def status_counts(rows):
    counts = {s: 0 for s in STATUSES}
    for r in rows:
        counts[r["status"]] += 1
    return counts


@app.route("/student")
@login_required(role="student")
def student_dashboard():
    conn = get_db()
    rows = conn.execute(
        "SELECT c.*, cat.category_name AS category "
        "FROM complaints c "
        "JOIN categories cat ON cat.category_id = c.category_id "
        "WHERE c.user_id = ? ORDER BY c.complaint_id DESC",
        (session["user_id"],)).fetchall()
    conn.close()
    return render_template("student_dashboard.html", complaints=rows,
                           counts=status_counts(rows),
                           categories=get_category_names())


@app.route("/student/complaints", methods=["POST"])
@login_required(role="student")
def submit_complaint():
    category = request.form.get("category", "")
    title = request.form.get("title", "").strip()
    location = request.form.get("location", "").strip()
    description = request.form.get("description", "").strip()

    conn = get_db()
    cat = conn.execute(
        "SELECT category_id FROM categories WHERE category_name = ?",
        (category,)).fetchone()

    if cat is None or not title or not location or not description:
        flash("Please fill all fields and choose a valid category.", "danger")
    elif len(title) < 3:
        flash("Title must be at least 3 characters.", "danger")
    elif len(description) < 10:
        flash("Description must be at least 10 characters.", "danger")
    else:
        conn.execute(
            "INSERT INTO complaints "
            "(user_id, category_id, title, description, location) "
            "VALUES (?, ?, ?, ?, ?)",
            (session["user_id"], cat["category_id"], title,
             description, location))
        conn.commit()
        flash("Complaint submitted. Status: Pending.", "success")
    conn.close()
    return redirect(url_for("student_dashboard"))


# ---------- Module 3: Admin (view, update status, summary) ----------

@app.route("/admin")
@login_required(role="admin")
def admin_dashboard():
    conn = get_db()
    rows = conn.execute(
        "SELECT c.*, cat.category_name AS category, u.full_name, u.reg_no "
        "FROM complaints c "
        "JOIN users u ON u.user_id = c.user_id "
        "JOIN categories cat ON cat.category_id = c.category_id "
        "ORDER BY c.complaint_id DESC").fetchall()
    conn.close()
    by_category = {name: 0 for name in get_category_names()}
    for r in rows:
        by_category[r["category"]] += 1
    return render_template("admin_dashboard.html", complaints=rows,
                           counts=status_counts(rows), statuses=STATUSES,
                           by_category=by_category)


@app.route("/admin/complaints/<int:complaint_id>/status", methods=["POST"])
@login_required(role="admin")
def update_status(complaint_id):
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Invalid status value.", "danger")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    row = conn.execute(
        "SELECT status FROM complaints WHERE complaint_id = ?",
        (complaint_id,)).fetchone()
    if row is None:
        conn.close()
        flash("Complaint not found.", "danger")
        return redirect(url_for("admin_dashboard"))

    old_status = row["status"]
    if old_status != status:
        conn.execute(
            "UPDATE complaints SET status = ? WHERE complaint_id = ?",
            (status, complaint_id))
        # Audit trail: who changed what, and when
        conn.execute(
            "INSERT INTO status_history "
            "(complaint_id, old_status, new_status, changed_by) "
            "VALUES (?, ?, ?, ?)",
            (complaint_id, old_status, status, session["user_id"]))
        conn.commit()
    conn.close()
    flash(f"CMP-{complaint_id:04d} updated to {status}.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    app.run(debug=True)