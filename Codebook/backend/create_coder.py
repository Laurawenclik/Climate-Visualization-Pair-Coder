from getpass import getpass
from werkzeug.security import generate_password_hash
from app import get_db_connection


def create_coder():
    print("Create a coder account")

    username = input("Username: ").strip()
    if not username:
        print("Username cannot be empty.")
        return

    coder_name = input("Coder name (existing identity): ").strip()
    if not coder_name:
        print("Coder name cannot be empty.")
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
            VALUES (%s, %s, 'coder', %s)
            """,
            (username, password_hash, coder_name)
        )

        conn.commit()
        print(f"Coder account '{username}' created successfully.")

    except Exception as error:
        if conn:
            conn.rollback()
        print("Unable to create coder account:", error)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    create_coder()