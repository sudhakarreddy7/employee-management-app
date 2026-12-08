
import getpass
from database import get_db, init_db
from auth import hash_password


def create_admin():
    init_db()

    username = input("Enter admin username: ").strip()
    password = getpass.getpass("Enter admin password: ")
    confirm = getpass.getpass("Confirm admin password: ")

    if not username or not password:
        print("Username and password are required.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    db = get_db()

    try:
        db.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, 'admin')
            """,
            (username, hash_password(password))
        )
        db.commit()
        print("Admin account created successfully.")

    except Exception as error:
        print("Could not create admin:", error)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
