# Climate Visu PostgreSQL Deployment

This directory contains a Docker Compose configuration for deploying the PostgreSQL database used by the **Climate Visualization Pair Coder** application.

The database name is `climate_visu`. The database is initialized by restoring an existing PostgreSQL backup containing the application tables and their data.

## Contents

- `compose.yaml` — PostgreSQL container configuration.
- `.env.example` — environment-variable template. It contains no real credentials.
- `backups/` — directory containing the PostgreSQL backup used for the initial database restoration.
- `.gitignore` — prevents local secrets and common database backup files from being committed.

The backup file must be provided separately and placed in the `backups/` directory before the initial restoration.

## Important security notes

- Do not expose PostgreSQL directly to the public Internet.
- The Compose file publishes PostgreSQL on `127.0.0.1` by default. This is intentionally safe for initial setup but does not allow remote coder computers to connect directly.
- Before enabling remote access, the Inria administrator must approve the access method and configure the required firewall/network rules. Prefer an approved private network/VPN or an SSH tunnel.
- Do not commit `.env` or share it through source control, email, or this deployment archive.
- Use a long, unique password and restrict access to `.env`.
- Database backups contain project data and must be stored securely.
- A Docker volume provides persistence across container recreation, but it is not a backup.
- PostgreSQL image initialization variables are applied only when the data directory is empty.
- The `postgres:16` tag is a major-version tag, not an immutable image digest. The administrator should follow the organization's image-update and security-patching policy.

## Prerequisites

- Docker Engine and Docker Compose plugin installed and supported on the host.
- Permission to run Docker Compose.
- An approved location for persistent database data and backups.
- The PostgreSQL backup file in Custom format (`.backup`).
- Approval from the server administrator for the chosen network/access model.

The host has been reported as CentOS Stream 8. Confirm with the administrator that the operating system is still supported under the organization's policy before deployment.

## Deployment steps

### 1. Prepare the deployment directory

Copy the deployment files to the server.

The expected directory structure is:

```text
Climate-Visu-PostgreSQL/
├── compose.yaml
├── .env.example
├── .gitignore
└── backups/
    └── climate_visu.backup
```



### 2. Create the server-side environment file

From this directory, copy the template:

```bash
cp .env.example .env
```

Edit `.env` and replace `POSTGRES_PASSWORD` with a long, unique random secret.

Protect the file from other users:

```bash
chmod 600 .env
```

Do not put the actual password in this README or in version control.

### 3. Start PostgreSQL

Start the PostgreSQL container:

```bash
docker compose pull
docker compose up -d
```

Check the container status:

```bash
docker compose ps
```

Check the logs if necessary:

```bash
docker compose logs --tail=100 postgres
```

Wait until PostgreSQL is ready:

```bash
docker compose exec postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

The official PostgreSQL image automatically creates the `climate_visu` database using the environment variables defined in `.env`.

### 4. Inspect the backup

Before restoring, inspect the archive contents:

```bash
docker compose exec postgres pg_restore --list /backups/climate_visu.backup
```

This command only lists the archive contents. It does not modify the database.

### 5. Restore the database

**Important: this is an initial installation step. The target database must be empty.**

Restore the backup:

```bash
docker compose exec postgres sh -c 'pg_restore --no-owner --no-acl --exit-on-error --single-transaction -U "$POSTGRES_USER" -d "$POSTGRES_DB" /backups/climate_visu.backup'
```

The command restores the database schema and data into `climate_visu`.

The `--no-owner` and `--no-acl` options prevent restoration from depending on PostgreSQL roles and permissions from the original environment.

The `--single-transaction` option ensures that the restoration is atomic: if an error occurs, the transaction is rolled back.

If restoration fails, inspect the error before attempting another restoration.

### 6. Verify the database and tables

List the application tables:

```bash
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt public.*"'
```

The expected application tables are:

- `public.result`
- `public.status`
- `public.app_users`



## Database initialization and persistence

The official PostgreSQL image creates the `climate_visu` database when initializing an empty data directory.

The database schema and data are then restored manually from the supplied backup using `pg_restore`.

The named Docker volume `climate_visu_data` stores the PostgreSQL database files and persists across container restarts and recreation.

**The backup restoration must only be performed during the initial installation.**

Restarting or recreating the container while retaining this volume does not recreate the database or restore the backup again.

Do not remove the volume to troubleshoot unless the administrator has confirmed that all data can be discarded. Removing a volume can permanently delete the database.

## Network access — do not enable until approved

The default `POSTGRES_BIND_IP=127.0.0.1` binds the published port to loopback on the host. Remote computers will not be able to connect with this default.

Do not change `POSTGRES_BIND_IP` to `0.0.0.0` as a shortcut.

The administrator must first select and approve the network architecture (for example, an approved VPN/private network or SSH tunnel), then configure the host firewall and PostgreSQL access controls accordingly.

The chosen configuration may require changes to Compose, `pg_hba.conf`, or both.

## Configure the local Flask applications

After the administrator confirms the network method, configure each coder's local Flask application with:

- Database host/address
- Database port
- Database name (`climate_visu`)
- Database username
- Database password

Keep credentials in a local environment file or another approved secrets mechanism, not in frontend JavaScript or committed source code.

The browser should communicate with the local Flask application; it should not connect directly to PostgreSQL.

## Backups and restore

The initial `.backup` file is used to initialize the database on the server.

After deployment, the administrator must establish a regular backup procedure.

A logical backup in PostgreSQL Custom format can be generated with:

```bash
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > climate_visu.backup
```

Store backups securely, outside the Docker container and preferably on approved protected storage.

Agree on:

- Backup frequency
- Retention period
- Backup storage location
- Access permissions
- Restoration testing procedure

A backup must be tested by restoring it into a separate test database before being considered reliable.

Do not overwrite the production database when testing a restoration.

## Troubleshooting

- **Container is unhealthy or will not start:** inspect `docker compose logs postgres`.
- **Backup file not found:** check that the file is in the `backups/` directory and that its filename matches the restoration command.
- **Backup cannot be read:** verify that it is a PostgreSQL Custom-format archive and that it is compatible with the PostgreSQL version.
- **Restoration errors:** inspect the PostgreSQL error message. With `--single-transaction`, a failed restoration is rolled back.
- **Remote connection fails:** confirm the approved VPN/tunnel/network route, host firewall, bind address, PostgreSQL access rules, and credentials with the administrator.
- **Port 5432 is already in use:** choose an approved alternative host port using `POSTGRES_PORT`, then use that port in client configuration.

## Deployment status

The following items must be confirmed before production use:

- [ ] Docker and Docker Compose are available and supported on the host.
- [ ] CentOS Stream 8 support status is confirmed.
- [ ] Persistent storage and backups are approved.
- [ ] The PostgreSQL backup file has been transferred securely to the server.
- [ ] The backup has been inspected with `pg_restore --list`.
- [ ] The database has been initialized and restored successfully.
- [ ] The `public.result` and `public.status` tables have been verified.
- [ ] Record counts have been checked against the source database.
- [ ] A secure remote access method is approved for external coders.
- [ ] Firewall and PostgreSQL access rules are configured and tested.
- [ ] Backup and restore procedures are tested.
