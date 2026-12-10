# Local PostgreSQL Setup

BeautyMatch uses a locally installed PostgreSQL server for development persistence, SQLAlchemy for database access, and Alembic for schema migrations. Navicat Premium can be used to provision and inspect the local database. No Docker service is required.

## Verified local environment

The Windows service `postgresql-x64-19` was observed running, with TCP port 5432 accepting local connections. The service executable directory is `D:\PostgreSQL17\bin`; the directory label does not match the binary version. The installed `postgres.exe`, `pg_ctl.exe`, `pg_config.exe`, and `psql.exe` report PostgreSQL 19.0, and the cluster catalog version is `202610061`. `psql.exe` is not currently on `PATH`; invoke it by its full path or add the installation `bin` directory to the user PATH.

The application environment currently has SQLAlchemy 2.1.9 and psycopg 3.3.9. The project declares compatible SQLAlchemy 2.x and psycopg 3.x ranges. Alembic is a project dependency and manages PostgreSQL schema changes.

### Local network binding

The current PostgreSQL configuration and active sockets were verified to listen only on `127.0.0.1` and `::1`. Keep it bound to loopback for local development. The service is `postgresql-x64-19`; its installed executable directory is named `D:\PostgreSQL17\bin`, but the server binaries report version 19.0. `psql.exe` is not on `PATH`, so run it by its full path or add that `bin` directory to the user PATH if desired.

## Create the development role and database in Navicat

Connect using the existing `BeautyMatch` administrator connection to the `postgres` database. Open a query window and run these statements separately. Replace the password placeholder locally with a strong random password from a password manager; do not send it in chat, save it in this repository, or commit a query containing it.

```sql
CREATE ROLE beautymatch_app LOGIN PASSWORD 'REPLACE_WITH_A_LOCAL_RANDOM_PASSWORD';
```

```sql
CREATE DATABASE beautymatch_dev
    OWNER beautymatch_app
    ENCODING 'UTF8';
```

The role owns the dedicated database and therefore has the privileges required to run the application and its Alembic migrations there. Do not grant superuser, role creation, or access to other databases.

In Navicat, add a separate connection for routine application work:

- Connection name: `BeautyMatch Development`
- Host: `127.0.0.1`
- Port: `5432`
- Initial database: `beautymatch_dev`
- Username: `beautymatch_app`
- Password: the local password entered when creating the role

Confirm the connection with:

```sql
SELECT version(), current_database(), current_user;
SHOW server_version_num;
```

The expected database and user are `beautymatch_dev` and `beautymatch_app`. Keep the connection local; do not expose PostgreSQL to public network interfaces.

## Configure the backend

Copy `.env.example` to `.env` only if `backend/.env` does not already exist. Preserve any existing local settings, including the session secret, and change only the database URL as needed:

```dotenv
DATABASE_URL=postgresql+psycopg://beautymatch_app:YOUR_URL_SAFE_LOCAL_PASSWORD@127.0.0.1:5432/beautymatch_dev
```

Use a URL-safe password (letters, digits, hyphens, and underscores) to avoid percent-encoding mistakes. If the password contains reserved URL characters, percent-encode it in the URL. Keep `.env` local; `.gitignore` excludes it. Never place the password in `.env.example`, source files, command history, screenshots, or documentation.

`backend/.env` is not read automatically by bare Python commands. For Alembic, load the URL from `.env` into the current PowerShell process without printing it:

```powershell
$databaseUrlLine = Get-Content .env | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
$env:DATABASE_URL = $databaseUrlLine.Substring('DATABASE_URL='.Length)
Remove-Variable databaseUrlLine
python -m alembic -c alembic.ini upgrade head
```

For the API, use Uvicorn's env-file option:

```powershell
python -m uvicorn app.main:app --reload --env-file .env
```

Bare Python commands such as the catalog importer do not automatically read `.env`. Before running an importer with `--apply`, load the URL into the current PowerShell process without displaying it:

```powershell
$databaseUrlLine = Get-Content .env | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
$env:DATABASE_URL = $databaseUrlLine.Substring('DATABASE_URL='.Length)
Remove-Variable databaseUrlLine
python scripts\import_catalog.py path\to\authorized-catalog.json --apply
Remove-Item Env:DATABASE_URL
```

The PostgreSQL application does not create tables at startup. Run Alembic migrations explicitly before starting it. SQLite remains available for isolated tests and existing local records are not automatically copied, modified, or deleted.

## Verify the PostgreSQL integration test

After applying migrations, load the application URL from `.env` as above, set `TEST_DATABASE_URL` in the current process to the same value, then run:

```powershell
$env:TEST_DATABASE_URL = $env:DATABASE_URL
python -m pytest -m postgresql -vv
```

The integration tests perform actual FastAPI analysis-record create/read/delete and catalog import/read/revocation/price round trips using the migrated PostgreSQL database and test-only landmarks. They do not claim real MediaPipe inference. Without `TEST_DATABASE_URL`, PostgreSQL tests are reported as skipped rather than passed. The Phase 4 run applied revision `20261210_0003` and passed both PostgreSQL tests.

## SQLite preservation

The existing `backend/beautymatch.sqlite3` file is not part of the PostgreSQL migration and is not modified or removed. PostgreSQL is selected only when `DATABASE_URL` points to PostgreSQL. SQLite-backed tests continue to create their isolated schema in memory; no SQLite analysis records are transferred.

## Migration workflow

Create a new revision after changing SQLAlchemy models:

```powershell
python -m alembic -c alembic.ini revision --autogenerate -m "Describe schema change"
```

Review the generated migration, then apply it:

```powershell
python -m alembic -c alembic.ini upgrade head
```

Do not use `create_all()` as a substitute for PostgreSQL migrations. Never run destructive downgrades against a database containing data without a reviewed backup and explicit approval.
