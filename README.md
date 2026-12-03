# SwasthSetu

SwasthSetu is an AI-assisted health-record and clinic platform. See
[`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) for product requirements and
[`ROADMAP.md`](ROADMAP.md) for the completed implementation phases. Follow-up
product improvements are tracked in
[`IMPROVEMENT_ROADMAP.md`](IMPROVEMENT_ROADMAP.md).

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

## Diabetes screening-pattern estimate

The patient dashboard offers an optional, non-diagnostic score based on age
and symptom answers. The authenticated endpoint is
`POST /api/v1/patients/me/diabetes-risk`; only patient accounts can use it.
Answers and results are processed for the request and are not stored.

The XGBoost pipeline uses the UCI Machine Learning Repository's **Early Stage
Diabetes Risk Prediction** dataset (520 survey records collected at one
hospital in Sylhet, Bangladesh). Dataset citation: UCI Machine Learning
Repository (2020), https://doi.org/10.24432/C5VG8H. The dataset is licensed
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source CSV
is not included in this repository; local training data is kept under the
ignored `data/` directory. Gender is excluded from the model inputs.

To reproduce training from the repository root in PowerShell:

```powershell
New-Item -ItemType Directory -Force .\data\raw | Out-Null
Invoke-WebRequest `
  -Uri "https://archive.ics.uci.edu/static/public/529/early+stage+diabetes+risk+prediction+dataset.zip" `
  -OutFile .\data\raw\uci-diabetes-529.zip
Expand-Archive .\data\raw\uci-diabetes-529.zip -DestinationPath .\data\raw -Force
.\.venv\Scripts\python.exe -m app.ml.train_diabetes_risk `
  --data .\data\raw\diabetes_data_upload.csv
```

The command performs a stratified 80/20 holdout split with a fixed seed,
reports balanced accuracy, positive-class precision/recall, negative-class
specificity, ROC AUC, and the confusion matrix, then serializes the fitted
pipeline and evaluation metadata with joblib to
`app/ml/artifacts/diabetes_risk.joblib`. The application loads that bundled
artifact by default. `DIABETES_RISK_MODEL_PATH` can point to a trusted local
artifact; never load a model file from an untrusted source because joblib files
are executable serialized objects.

For the bundled run (scikit-learn 1.7.2, XGBoost 3.1.3), the 104-row holdout
produced balanced accuracy 0.9844, positive-class precision 1.0000, recall
0.9688, negative-class specificity 1.0000, and ROC AUC 1.0000 (40 true
negatives, 0 false positives, 2 false negatives, 62 true positives). These
are exploratory statistics from one small split, not clinical performance;
the unusually high values do not establish validity or generalizability.

Example request (replace the token and answer fields with the patient's own
answers):

```http
POST /api/v1/patients/me/diabetes-risk
Authorization: Bearer <patient-access-token>
Content-Type: application/json
```

```json
{
  "age": 42,
  "polyuria": true,
  "polydipsia": true,
  "sudden_weight_loss": false,
  "weakness": true,
  "polyphagia": false,
  "genital_thrush": false,
  "visual_blurring": false,
  "itching": true,
  "irritability": false,
  "delayed_healing": false,
  "partial_paresis": false,
  "muscle_stiffness": true,
  "alopecia": false,
  "obesity": false
}
```

The result is an uncalibrated model score for the survey's positive label, not
a probability of having diabetes, diagnosis, or treatment advice. A small,
single-hospital survey and one held-out split do not establish clinical
validity, generalizability, or fairness; symptoms and labels may reflect
survey/population bias. Do not use this demo for screening decisions or
treatment. Users with concerns should consult a licensed healthcare
professional. The model's reported holdout metrics are exploratory only and
must not be presented as clinical performance.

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

## Environment and deployment notes

- Required: `SECRET_KEY`, `DATABASE_URL`, and `TEST_DATABASE_URL`.
- Optional integrations: `GEMINI_API_KEY` and `GEMINI_MODEL` for lab analysis
  and prescription digitization; `DIABETES_RISK_MODEL_PATH` to override the
  bundled model path. Set `FLASK_DEBUG=false` outside local development.
- Never commit `.env`, downloaded training data, access tokens, or real patient
  records. Rotate any secret that has been exposed.
- The Flask development server is for local development only. For deployment,
  use a production WSGI server behind HTTPS, configure production secrets and
  least-privilege database credentials, use private durable storage for
  uploads, and establish backups, monitoring, and incident-response procedures.
- This project is a demo, not a medical device or a production-ready
  healthcare service. Complete a qualified security, privacy, and regulatory
  review before using real patient data.
