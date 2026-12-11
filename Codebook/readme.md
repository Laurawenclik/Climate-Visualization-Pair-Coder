# Climate Visualization Pair Coder — Installation and Configuration Guide

## 1. Overview

Climate Visualization Pair Coder is a web application for collaborative coding of scientific figures and media visualizations.

The application uses:
- **Flask** for the backend.
- **Gunicorn** to run the Flask application.
- **PostgreSQL** to store user accounts, coding results, and progress.
- **Docker Compose** to run the application and database.

The Docker deployment includes three services:

| Service | Purpose |
|---|---|
| `postgres` | Runs the PostgreSQL database and restores the initial backup. |
| `init-users` | Creates the initial coder accounts and exports their credentials. |
| `web` | Runs the Flask application using Gunicorn. |

The database and application files are stored in persistent volumes or shared folders.




## 2. Project structure

The main project structure is:

```text
Codebook/
├── compose.yaml
├── Dockerfile
├── .env
├── .env.example
│
├── backups/
│   └── climate_visu.backup
│
├── database-init/
│   └── 01-restore.sh
│
├── exports/
│   └── user_credentials.xlsx
│
└── backend/
    ├── app.py
    ├── create_users.py
    ├── requirements.txt
    └── storage/
        ├── media/
        └── scientific_images/
```

## 4. Configure environment variables

Before starting the application, create a `.env` file in the `Codebook/` directory.

If necessary, copy `.env.example` and rename the copy to `.env`.

The file must contain:

```env
POSTGRES_DB=climate_visu
POSTGRES_USER=postgres
POSTGRES_PASSWORD=YOUR_DATABASE_PASSWORD

POSTGRES_BIND_IP=127.0.0.1
POSTGRES_PORT=5432

FLASK_SECRET_KEY=YOUR_FLASK_SECRET_KEY
```
Choose a strong password for `POSTGRES_PASSWORD`.

### Flask secret key

`FLASK_SECRET_KEY` is used by Flask to sign sessions.

Generate a secure key using Python:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated value into `.env`.

**Security:**
- Never share the `.env` file.
- Never commit it to a public Git repository.
- Keep `.env.example` as a template without real passwords or secret keys.

## 5. Start the application

Open PowerShell in the `Codebook/` directory.

Build the Docker images:

```powershell
docker compose build
```

Start the application:

```powershell
docker compose up -d
```

Docker Compose automatically starts the services in the correct order:

1. PostgreSQL starts.
2. On the first initialization, the database backup is restored.
3. The `init-users` service waits for the database tables to become available.
4. The initial coder accounts are created.
5. The credentials are exported to `exports/user_credentials.xlsx`.
6. The Flask application starts using Gunicorn.

The application is then available at:

**http://localhost:8000**

The credentials file is available in:

```text
Codebook/exports/user_credentials.xlsx
```

It contains the usernames and automatically generated passwords for the initial coder accounts.

Share each account's credentials securely with its corresponding user.


## 6. Adding or modifying coder accounts

The initial coder accounts are defined in:

```text
backend/create_users.py
```

The current list is:

```python
USERS = ["Vanessa", "Laura", "Yongyi", "Maria"]
```

To change the initial list, modify this variable.

Each account is created with:
- A username corresponding to the coder's name.
- A generated password.
- A hashed password stored in PostgreSQL.
- The `coder` role.
- A coder name corresponding to the username.

### Important: adding users after the initial deployment

The initialization script is designed for the first deployment. It does not automatically add new users when some accounts already exist.

Therefore, adding a name to `USERS` after the initial setup is not sufficient.

For subsequent additions, use an administrator account and the application's user-management functionality, if available, or create a dedicated account-management procedure that inserts only missing users and securely exports their credentials.

Do not delete existing accounts just to rerun the initialization script.




## 7. Stop and restart the application

Stop the services:

```powershell
docker compose stop
```

Restart them:

```powershell
docker compose start
```

To stop and remove the containers without deleting the database volume:

```powershell
docker compose down
```

To rebuild and restart after modifying the application:

```powershell
docker compose up -d --build
```

The PostgreSQL data volume is preserved by these commands.


