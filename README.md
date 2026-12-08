
# Eidiko Employee Management Portal

Employee Management Portal developed for Eidiko Systems Integrators.

## Features

- Admin and employee authentication
- Employee account management
- Employee directory
- Employee profile pictures
- Attendance check-in and check-out
- Admin attendance management
- Task assignment
- Task status tracking
- SQLite database

## Technology Stack

- Python
- Flask
- Flask-Login
- SQLite
- HTML
- CSS
- JavaScript
- Docker
- OpenShift

## Project Structure

```text
employee-management-app/
├── app.py
├── auth.py
├── database.py
├── create_admin.py
├── Dockerfile
├── requirements.txt
├── .gitignore
├── README.md
├── static/
│   ├── style.css
│   ├── script.js
│   └── uploads/
└── templates/
    ├── login.html
    ├── index.html
    ├── dashboard.html
    ├── employees.html
    ├── attendance.html
    └── tasks.html
```

## Local Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Initialize the database and create the first administrator:

```bash
python create_admin.py
```

Start the application:

```bash
python app.py
```

Open:

http://localhost:8080

## OpenShift Deployment

Configure a persistent volume mounted at `/data`.

Set the following environment variables:

```text
DB_PATH=/data/employees.db
FLASK_SECRET_KEY=<secure-secret>
```

Create the administrator account after persistent storage is configured.

## Important

This project is a learning and development starting point. Add CSRF protection, production-grade database management, secure upload validation and HTTPS before using it for real company employee records.

