# Climate Visualization Pair Coder — Administrator Guide

## 1. Overview

Climate Visualization Pair Coder is a web application for collaborative coding of pairs of scientific figures and media visualizations.

The application uses:
- **Flask** for the backend and API.
- **PostgreSQL** for user accounts, coding results, and coding progress.
- **HTML, CSS and JavaScript** for the frontend.
- **Local file storage** for media datasets, media images, and uploaded scientific figures.

This document describes how to install, configure, run, and maintain the application.

## 2. Requirements

- Python 3
- PostgreSQL
- pip

## 3. Project structure

```text
Climate-Visualization-Pair-Coder/
│
├── Codebook/
│   ├── index.html
│   ├── ... (frontend files)
│   ├── backend/
│   │   ├── app.py
│   │   ├── create_admin.py
│   │   ├── requirements.txt
│   │   └── storage/
│   │       ├── media/
│   │       │   ├── bbc/
│   │       │   └── guardian/
│   │       │   └── ..
│   │       └── scientific_images/
│   │
│   └── database.sql
│
└── README.md
```

## 4. PostgreSQL setup

### 4.1. Create the database

Create a PostgreSQL database named `climate_visu`.

The database backup is provided, restore it using PostgreSQL or pgAdmin.


```text
Codebook/backups/climate_visu.backup
```

This script creates the tables and constraints required by the application.

### 4.2. Configure the database connection

Open `Codebook/backend/app.py` and adapt `DB_CONFIG` to the PostgreSQL installation:

```python
DB_CONFIG = {
    "host": "DATABASE_HOST",
    "port": "5432",
    "dbname": "climate_visu",
    "user": "DATABASE_USER",
    "password": "DATABASE_PASSWORD",
}
```

Use the appropriate database credentials for the server.

## 5. Install Python dependencies

Open a terminal in the backend directory:

```bash
cd Codebook/backend
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## 6. Configure the application

### 6.1. Set the Flask secret key

The application requires a secret key to manage user sessions.

Generate a key using Python.
```
python -c "import secrets; print(secrets.token_hex(32))"

```
In PowerShell:

```powershell
$env:FLASK_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

On Linux:

```bash
export FLASK_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
```

Keep this key private. Do not commit it to the repository.

The key must remain unchanged between application restarts if existing user sessions are to remain valid.

Configure it persistently on the server rather than generating a new key at every startup.

### 6.2. Create the administrator account

From the backend directory, run:

```bash
python create_admin.py
```

Follow the instructions to create the administrator account.

The administrator account is used to manage application users and access coding data.

### 6.3. Create coder accounts

Coder accounts must be created before users can access the application.

Use the administrator interface to manage user accounts.

## 7. Media datasets and file storage

The application uses local files for media datasets and images. PostgreSQL stores coding data and file references, but does not store the image files themselves.

The expected storage structure is:

```text
backend/
└── storage/
    ├── media/
    │   ├── bbc/
    │   │   ├── bbc_images_dataviz_dedup.csv
    │   │   └── bbc_images_dataviz_dedup/
    │   │
    │   └── guardian/
    │       ├── guardian_images_dataviz_dedup.csv
    │       └── guardian_images_dataviz_dedup/
    │
    └── scientific_images/
        ├── coder_1/
        ├── coder_2/
        └── ...
```

Each media source directory contains:
- The CSV file with media image metadata.
- The corresponding directory containing the image files.

Scientific figures uploaded by coders are stored separately, in a directory associated with each coder.

Make sure that all CSV files and image directories are copied to the server before starting the application.

If the storage directory is located elsewhere, configure the application using the `STORAGE_DIR` environment variable.

## 8. Start the Flask application

From the backend directory, run:

```bash
python app.py
```

The application is available locally at:

```text
http://127.0.0.1:5000
```

For access from other machines, configure Flask to listen on the appropriate network interface and configure the server firewall and network access accordingly.

**Note:** `python app.py` is suitable for development and initial testing. For permanent production deployment, use a production WSGI server and a service manager such as systemd.

### Check the database connection

Open:

```text
http://127.0.0.1:5000/api/health
```

A successful connection should return:

```json
{
  "status": "ok",
  "database": "connected"
}
```

