import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, g

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "db.sqlite")
PER_PAGE = 5
DEPARTMENTS = ["HR", "Engineering", "Sales", "Finance", "Marketing", "Operations"]


# ---------- Database helpers ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Delete the DB if it exists, then create it fresh."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            department TEXT NOT NULL,
            position TEXT NOT NULL,
            salary REAL
        )
        """
    )
    conn.commit()
    conn.close()


# ---------- Routes ----------
@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    page = max(request.args.get("page", 1, type=int), 1)

    where, params = [], []
    if q:
        where.append("(name LIKE ? OR email LIKE ? OR position LIKE ?)")
        params += [f"%{q}%"] * 3
    if department:
        where.append("department = ?")
        params.append(department)
    where_sql = "WHERE " + " AND ".join(where) if where else ""

    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM employees {where_sql}", params).fetchone()[0]
    total_pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(page, total_pages)

    employees = db.execute(
        f"SELECT * FROM employees {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [PER_PAGE, (page - 1) * PER_PAGE],
    ).fetchall()

    return render_template(
        "index.html",
        employees=employees,
        departments=DEPARTMENTS,
        q=q,
        department=department,
        page=page,
        total_pages=total_pages,
        total=total,
    )


@app.route("/add", methods=["POST"])
def add():
    f = request.form
    try:
        db = get_db()
        db.execute(
            "INSERT INTO employees (name, email, phone, department, position, salary) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                f["name"].strip(),
                f["email"].strip(),
                f.get("phone", "").strip(),
                f["department"],
                f["position"].strip(),
                f.get("salary") or None,
            ),
        )
        db.commit()
        flash("Employee added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("An employee with that email already exists.", "danger")
    return redirect(url_for("index"))


@app.route("/edit/<int:emp_id>", methods=["POST"])
def edit(emp_id):
    f = request.form
    try:
        db = get_db()
        db.execute(
            "UPDATE employees SET name=?, email=?, phone=?, department=?, position=?, salary=? "
            "WHERE id=?",
            (
                f["name"].strip(),
                f["email"].strip(),
                f.get("phone", "").strip(),
                f["department"],
                f["position"].strip(),
                f.get("salary") or None,
                emp_id,
            ),
        )
        db.commit()
        flash("Employee updated successfully.", "success")
    except sqlite3.IntegrityError:
        flash("An employee with that email already exists.", "danger")
    return redirect(url_for("index"))


@app.route("/delete/<int:emp_id>", methods=["POST"])
def delete(emp_id):
    db = get_db()
    db.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
    db.commit()
    flash("Employee deleted.", "warning")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, use_reloader=False)