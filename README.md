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
   .\.venv\Scripts\python.exe -m flask --app run.py db upgrade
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

## Authentication

- `POST /api/v1/auth/register` creates a patient account. Public registration
  does not accept a role; doctor/admin accounts cannot be self-created.
- `POST /api/v1/auth/login` returns a short-lived Bearer access token.
- `GET /api/v1/auth/me` returns the authenticated account.
- Privileged accounts are provisioned only from a trusted local shell. The
  command prompts for a password without echoing it:

  ```powershell
  .\.venv\Scripts\python.exe -m flask --app run.py create-user --email doctor@example.com --role doctor
  .\.venv\Scripts\python.exe -m flask --app run.py create-user --email admin@example.com --role admin
  ```

  Provisioned accounts use the same password policy and hashing as patient
  accounts. Access-control checks load the current role from the database, not
  from a client-supplied field or stale JWT role claim.

## Patient profiles

Patient-only endpoints:

- `GET /api/v1/patients/me/profile`
- `PATCH /api/v1/patients/me/profile`
- `POST /api/v1/patients/me/family-members`
- `GET /api/v1/patients/me/family-members`
- `GET /api/v1/patients/me/family-members/<id>`
- `PATCH /api/v1/patients/me/family-members/<id>`
- `DELETE /api/v1/patients/me/family-members/<id>`

## Health records and vitals

Patient-only endpoints:

- `POST /api/v1/patients/me/reports`
- `GET /api/v1/patients/me/reports`
- `GET /api/v1/patients/me/reports/<id>`
- `GET /api/v1/patients/me/reports/<id>/download`
- `DELETE /api/v1/patients/me/reports/<id>`
- `POST /api/v1/patients/me/vitals`
- `GET /api/v1/patients/me/vitals`
- `GET /api/v1/patients/me/timeline`

Report uploads accept PDF, JPEG, and PNG files up to 10 MB. Stored filenames
are generated internally and are never returned or accepted as user IDs.

## Lab report analysis

Patient-only analysis endpoints:

- `POST /api/v1/patients/me/reports/<id>/analysis`
- `GET /api/v1/patients/me/reports/<id>/analysis`

Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in `.env`. The provider is
called only by the Flask backend. Model output must match the strict JSON
schema and include uncertainty plus doctor-guidance text. Invalid JSON,
provider failures, and unconfigured providers return explicit error responses;
they do not return success-shaped fallback analysis.

## Appointments

- `POST /api/v1/appointments/doctor/availability` — doctor sets a slot window.
- `GET /api/v1/appointments/slots?doctor_id=<id>&date=YYYY-MM-DD`
- `POST /api/v1/appointments` — patient books an active slot.
- `GET /api/v1/appointments/me`
- `POST /api/v1/appointments/<id>/cancel`
- `POST /api/v1/appointments/<id>/reschedule`

Booking locks the slot row for update and deactivates the slot before creating
the appointment. Patient overlap checks and database uniqueness protect against
double booking. Conflicts use HTTP 409 with the standard JSON envelope.

## Prescription digitization and e-prescriptions

Upload a prescription image as a patient health report with
`report_type=prescription`, then request extraction:

- `POST /api/v1/patients/me/reports/<report_id>/prescription-extraction`
- `GET /api/v1/patients/me/reports/<report_id>/prescription-extraction`
- `PATCH /api/v1/patients/me/prescription-drafts/<draft_id>`

Digitization accepts JPEG and PNG images and uses the configured Gemini provider.
Extracted medicine, dose, and frequency values are returned as
`prescription_type: "extracted_draft"` with `doctor_issued: false` and
`requires_review: true`. Patients can correct draft values; extraction never
creates a confirmed prescription.

Only the doctor assigned to a booked appointment can issue an e-prescription:

- `POST /api/v1/doctors/me/appointments/<appointment_id>/prescriptions`
- `GET /api/v1/doctors/me/prescriptions`
- `GET /api/v1/doctors/me/prescriptions/<prescription_id>`
- `GET /api/v1/patients/me/prescriptions`
- `GET /api/v1/patients/me/prescriptions/<prescription_id>`

The create request contains a non-empty `medicines` array, where each item has
`medicine`, `dose`, and `frequency`; it may include `source_draft_id` to retain
the extraction audit link. Doctor-issued prescriptions are separately marked
with `prescription_type: "doctor_issued"`, `status: "issued"`, and
`doctor_issued: true`. Patients cannot issue prescriptions, and patients/doctors
can access only prescriptions belonging to them. Extracted text is informational
and must be reviewed by a doctor; it is not medical advice or a prescription.

## Doctor dashboard and admin verification

Doctor and admin users can sign in to the role-specific dashboard:

- `GET /api/v1/doctors/me/dashboard` — verified doctor's booked appointments for today.
- `GET /api/v1/doctors/me/appointments/<appointment_id>/patient-history` —
  account-owner profile, reports, and vitals for that doctor's booked appointment.
- `GET /api/v1/admin/dashboard` — user, doctor-verification, and appointment counts.
- `GET /api/v1/admin/doctors` — doctor accounts and their verification state.
- `PATCH /api/v1/admin/doctors/<doctor_id>/verification` with
  `{"verified": true}` or `{"verified": false}` — verify or revoke a doctor.

New doctor accounts begin unverified. Only admins can change verification;
the last verification action records its timestamp and admin ID. Unverified
doctors cannot set availability or use doctor dashboard/prescription operations,
and their slots are hidden from patients and cannot be booked. Patient history
is returned only to the verified doctor assigned to that currently booked
appointment; family-member records are not included. The responsive web
dashboard supports doctor appointment/history views and admin verification.
It exposes accessible loading, empty, pending-verification, and error states.

Database schema changes are managed by Flask-Migrate. After changing models,
create and review a migration, then apply it:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db migrate -m "describe schema change"
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
```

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
