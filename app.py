from flask import Flask, request, redirect
import os
import sqlite3

app = Flask(__name__)

def get_db():
    return sqlite3.connect("/tmp/employees.db")

@app.route("/")
def home():
    db = get_db()
    employees = db.execute("SELECT id, name, role FROM employees").fetchall()
    db.close()

    rows = "".join(
        f"<tr><td>{e[0]}</td><td>{e[1]}</td><td>{e[2]}</td></tr>"
        for e in employees
    )

    return f"""
    <h1>Employee Management - CI/CD Test</h1>
    <form action='/add' method='post'>
      <input name='name' placeholder='Employee Name' required>
      <input name='role' placeholder='Employee Role' required>
      <button>Add Employee</button>
    </form>
    <table border='1'>
      <tr><th>ID</th><th>Name</th><th>Role</th></tr>
      {rows}
    </table>
    """

@app.route("/add", methods=["POST"])
def add():
    db = get_db()
    db.execute(
        "INSERT INTO employees (name, role) VALUES (?, ?)",
        (request.form["name"], request.form["role"])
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
