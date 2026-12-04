from getpass import getpass
from werkzeug.security import generate_password_hash

from app import get_db_connection


def create_admin():

    print("Create application administrator")
    username = input("Username: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    password = getpass("Password: ")
    password_confirmation = getpass("Confirm password: ")

    if password != password_confirmation:
        print("Passwords do not match.")
        return

    # if len(password) < 12:
    #     print("Password must contain at least 12 characters.")
    #     return

    password_hash = generate_password_hash(password)
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO public.app_users
                (username, password_hash, role, coder_name)
            VALUES (%s, %s, 'admin', NULL)
            """,
            (username, password_hash)
        )

        conn.commit()

        print(f"Administrator '{username}' created successfully.")

    except Exception as error:
        if conn:
            conn.rollback()

        print("Unable to create administrator:", error)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    create_admin()