"""Create LabReady's local MySQL database and write its settings to backend/.env.

The root password is only used for this connection and is never saved.
"""

import getpass
import secrets
import sys
from pathlib import Path

import pymysql

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
HOST, PORT = "127.0.0.1", 3306
DB_NAME = DB_USER = "labready"


def main():
    if ENV_FILE.exists():
        sys.exit(f"{ENV_FILE} already exists. Nothing was changed.")

    root_password = getpass.getpass("MySQL root password (typing stays hidden): ")
    app_password = secrets.token_urlsafe(24)
    try:
        root = pymysql.connect(host=HOST, port=PORT, user="root", password=root_password)
        with root, root.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4")
            account = (DB_USER, "localhost")
            cursor.execute("CREATE USER IF NOT EXISTS %s@%s", account)
            cursor.execute("ALTER USER %s@%s IDENTIFIED BY %s", (*account, app_password))
            # The app can only touch its own database and Django's test copy of it.
            for database in (DB_NAME, rf"test\_{DB_NAME}"):
                cursor.execute(f"GRANT ALL PRIVILEGES ON `{database}`.* TO %s@%s", account)
        pymysql.connect(
            host=HOST, port=PORT, user=DB_USER, password=app_password, database=DB_NAME
        ).close()
    except pymysql.MySQLError as error:
        sys.exit(f"MySQL setup failed: {error}")

    ENV_FILE.write_text(
        "DJANGO_DEBUG=true\n"
        f"DJANGO_SECRET_KEY={secrets.token_urlsafe(50)}\n"
        "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1\n"
        f"DB_NAME={DB_NAME}\n"
        f"DB_USER={DB_USER}\n"
        f"DB_PASSWORD={app_password}\n"
        f"DB_HOST={HOST}\n"
        f"DB_PORT={PORT}\n",
        encoding="utf-8",
    )
    print("Done. The database is ready and its settings are saved in backend/.env.")


if __name__ == "__main__":
    main()
