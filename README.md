# SwasthSetu

SwasthSetu is an AI-assisted health-record and clinic platform. See
[`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) for product requirements and
[`ROADMAP.md`](ROADMAP.md) for the phase-by-phase implementation checklist.

## Local setup (Windows PowerShell)

Requirements: Python 3.13 and a running MySQL 8 server.

1. Create an isolated environment and install dependencies:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Create the local environment file and replace every placeholder:

   ```powershell
   Copy-Item .env.example .env
   ```

   Set a private, random `SECRET_KEY`, plus valid `DATABASE_URL` and
   `TEST_DATABASE_URL` MySQL URLs. Never commit `.env`.

3. Create separate application and test databases/users in MySQL. For example,
   run the following as a MySQL administrator and replace the example
   passwords with private values:

   ```sql
   CREATE DATABASE swasthsetu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE DATABASE swasthsetu_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'swasthsetu_app'@'localhost' IDENTIFIED BY 'replace-with-private-password';
   CREATE USER 'swasthsetu_test'@'localhost' IDENTIFIED BY 'replace-with-private-password';
   GRANT ALL PRIVILEGES ON swasthsetu.* TO 'swasthsetu_app'@'localhost';
   GRANT ALL PRIVILEGES ON swasthsetu_test.* TO 'swasthsetu_test'@'localhost';
   ```

4. Verify the test database connection, then start the app:

   ```powershell
   .\.venv\Scripts\python.exe -m scripts.check_database --test
   .\.venv\Scripts\python.exe run.py
   ```

   App startup reports a clear configuration error if required environment
   values are missing. Database connection is checked separately so a database
   outage is not hidden.

## API foundation

The initial health endpoint is `GET /api/v1/health`. It returns the common
response envelope, for example:

```json
{
  "success": true,
  "data": {"status": "ok"},
  "error": null
}
```

API routes are registered as Flask Blueprints under `app/api`. Keep business
logic in `app/services`, database access in `app/repositories`, and SQLAlchemy
models in `app/models`. Use the shared helpers in `app/utils` for response
formatting, API errors, and JSON request validation.

## Tests

Run the setup tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The database smoke check is intentionally explicit and uses the separate test
database:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_database --test
```
