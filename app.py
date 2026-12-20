import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "hospital-secret-key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "db.sqlite")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    # Delete existing DB and regenerate
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            phone TEXT,
            address TEXT
        );

        CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT NOT NULL,
            phone TEXT
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'Scheduled',
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
        );
    """)

    # Sample data
    cur.executemany(
        "INSERT INTO doctors (name, specialization, phone) VALUES (?, ?, ?)",
        [
            ("Dr. Anil Kumar", "Cardiology", "9876543210"),
            ("Dr. Sneha Patil", "Pediatrics", "9876501234"),
            ("Dr. Rahul Desai", "Orthopedics", "9123456780"),
        ],
    )
    cur.executemany(
        "INSERT INTO patients (name, age, gender, phone, address) VALUES (?, ?, ?, ?, ?)",
        [
            ("Ravi Shetty", 45, "Male", "9988776655", "Belagavi"),
            ("Meena Joshi", 32, "Female", "9090909090", "Hubballi"),
        ],
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    conn = get_db()
    patients = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    doctors = conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
    appointments = conn.execute("""
        SELECT a.id, a.date, a.time, a.reason, a.status,
               p.name AS patient_name, d.name AS doctor_name
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.date DESC, a.time DESC
    """).fetchall()
    conn.close()
    return render_template(
        "index.html",
        patients=patients,
        doctors=doctors,
        appointments=appointments,
    )


# ---------- Patients ----------
@app.route("/patients/add", methods=["POST"])
def add_patient():
    f = request.form
    conn = get_db()
    conn.execute(
        "INSERT INTO patients (name, age, gender, phone, address) VALUES (?, ?, ?, ?, ?)",
        (f["name"], f["age"], f["gender"], f.get("phone"), f.get("address")),
    )
    conn.commit()
    conn.close()
    flash("Patient added successfully.", "success")
    return redirect(url_for("index") + "#patients")


@app.route("/patients/delete/<int:pid>", methods=["POST"])
def delete_patient(pid):
    conn = get_db()
    conn.execute("DELETE FROM patients WHERE id = ?", (pid,))
    conn.commit()
    conn.close()
    flash("Patient deleted.", "warning")
    return redirect(url_for("index") + "#patients")


# ---------- Doctors ----------
@app.route("/doctors/add", methods=["POST"])
def add_doctor():
    f = request.form
    conn = get_db()
    conn.execute(
        "INSERT INTO doctors (name, specialization, phone) VALUES (?, ?, ?)",
        (f["name"], f["specialization"], f.get("phone")),
    )
    conn.commit()
    conn.close()
    flash("Doctor added successfully.", "success")
    return redirect(url_for("index") + "#doctors")


@app.route("/doctors/delete/<int:did>", methods=["POST"])
def delete_doctor(did):
    conn = get_db()
    conn.execute("DELETE FROM doctors WHERE id = ?", (did,))
    conn.commit()
    conn.close()
    flash("Doctor deleted.", "warning")
    return redirect(url_for("index") + "#doctors")


# ---------- Appointments ----------
@app.route("/appointments/add", methods=["POST"])
def add_appointment():
    f = request.form
    conn = get_db()
    conn.execute(
        "INSERT INTO appointments (patient_id, doctor_id, date, time, reason) VALUES (?, ?, ?, ?, ?)",
        (f["patient_id"], f["doctor_id"], f["date"], f["time"], f.get("reason")),
    )
    conn.commit()
    conn.close()
    flash("Appointment booked.", "success")
    return redirect(url_for("index") + "#appointments")


@app.route("/appointments/status/<int:aid>", methods=["POST"])
def update_status(aid):
    status = request.form["status"]
    conn = get_db()
    conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, aid))
    conn.commit()
    conn.close()
    flash("Appointment status updated.", "info")
    return redirect(url_for("index") + "#appointments")


@app.route("/appointments/delete/<int:aid>", methods=["POST"])
def delete_appointment(aid):
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id = ?", (aid,))
    conn.commit()
    conn.close()
    flash("Appointment deleted.", "warning")
    return redirect(url_for("index") + "#appointments")


if __name__ == "__main__":
    init_db()
    app.run(debug=False)