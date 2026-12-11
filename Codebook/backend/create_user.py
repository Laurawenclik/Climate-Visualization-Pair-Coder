
import secrets
from pathlib import Path

from openpyxl import Workbook
from werkzeug.security import generate_password_hash
import time
import psycopg2

from app import get_db_connection


USERS = ["Vanessa", "Laura", "Yongyi", "Maria"]

EXPORT_DIR = Path("/exports")
EXPORT_FILE = EXPORT_DIR / "user_credentials.xlsx"


def create_users():
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT username, coder_name
            FROM public.app_users
            WHERE username = ANY(%s)
               OR coder_name = ANY(%s)
            """,
            (USERS, USERS)
        )

        existing_users = cursor.fetchall()

        if existing_users:
            existing_names = {row[0] for row in existing_users}

            if all(name in existing_names for name in USERS):
                print("All user accounts already exist. Nothing to do.")
                return

            raise RuntimeError(
                "Some user accounts already exist. "
                "Please check the app_users table before continuing."
            )

        credentials = []

        for username in USERS:
            password = secrets.token_urlsafe(16)

            cursor.execute(
                """
                INSERT INTO public.app_users
                    (username, password_hash, role, coder_name, is_active)
                VALUES (%s, %s, 'coder', %s, TRUE)
                """,
                (
                    username,
                    generate_password_hash(password),
                    username
                )
            )

            credentials.append((username, password, username, "coder"))

        conn.commit()

        EXPORT_DIR.mkdir(parents=True, exist_ok=True)

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "User credentials"

        sheet.append(["Username", "Password", "Coder name", "Role"])

        for user in credentials:
            sheet.append(user)

        for column, width in {"A": 18, "B": 30, "C": 18, "D": 15}.items():
            sheet.column_dimensions[column].width = width

        workbook.save(EXPORT_FILE)

        print("Four user accounts created successfully.")
        print(f"Credentials exported to: {EXPORT_FILE}")

    except Exception as error:
        if conn:
            conn.rollback()

        print("Unable to create user accounts:", error)
        raise

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def wait_for_database():
    for attempt in range(60):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT to_regclass('public.app_users')
            """)

            result = cursor.fetchone()[0]

            cursor.close()
            conn.close()

            if result is not None:
                return

        except psycopg2.OperationalError:
            pass

        time.sleep(2)

    raise RuntimeError("Database or app_users table is not ready.")
if __name__ == "__main__":
    wait_for_database()
    create_users()
