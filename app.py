from flask import Flask, request, redirect, render_template
import sqlite3

app = Flask(__name__)

def get_db():
    return sqlite3.connect("/tmp/employees.db")

@app.route("/")
def home():
    db = get_db()
    employees = db.execute(
        "SELECT id, name, role FROM employees ORDER BY id DESC"
    ).fetchall()
    db.close()
    return render_template("index.html", employees=employees)

@app.route("/add", methods=["POST"])
def add():
    name = request.form["name"].strip()
    role = request.form["role"].strip()

    if name and role:
        db = get_db()
        db.execute(
            "INSERT INTO employees (name, role) VALUES (?, ?)",
            (name, role)
        )
        db.commit()
        db.close()

    return redirect("/")

if __name__ == "__main__":
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)
    db.commit()
    db.close()

    app.run(host="0.0.0.0", port=8080)

