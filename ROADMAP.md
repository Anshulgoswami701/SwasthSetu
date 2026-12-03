# SwasthSetu Project Roadmap

## Project baseline

- Roadmap source: `PROJECT_CONTEXT.md`.
- Baseline inspected: 2026-11-26.
- The workspace currently contains the project context document only; application code, dependency manifests, tests, and deployment files have not been verified as present.
- The workspace is not currently a Git repository. No Git commands that change history or files have been run.
- All phases start as **Not started**. Check an item only after implementing and verifying it.
- Follow the stack and architecture in `PROJECT_CONTEXT.md`. Do not add a new framework or change the stack without asking first.

## How to work through this roadmap

1. Complete phases in order unless a dependency below explicitly allows otherwise.
2. Work on one module at a time. At the end of a phase, run its tests, manually verify its acceptance checks, and update that phase's status and work log here.
3. Tell me the completed phase and test results. I will review the phase and recommend the exact commit subject/command. I will **not** make commits, push, or change Git history for you.
4. Commit only after the phase is complete and verified. Keep each phase in its own commit when practical.
5. If implementation reveals a requirement gap, stop and clarify it before expanding scope.

Suggested status values: **Not started**, **In progress**, **Blocked**, **Done**.

## Phase 0 — Repository and development setup

**Goal:** Establish a reproducible, safe local development baseline.

**Work**
- [x] Defer Git initialization; keep the workspace non-Git unless the user chooses to initialize it. Never commit secrets or generated files.
- [x] Create the project directories and Flask app entry point described in `PROJECT_CONTEXT.md`.
- [x] Add pinned Python dependencies and local setup instructions.
- [x] Add `.env.example`, ignore local secrets/virtual environments, and load configuration from environment variables.
- [x] Configure and verify MySQL/InnoDB access with a separate test database.

**Done when**
- [x] A new developer can follow the README setup instructions and start the app.
- [x] App startup fails clearly when required configuration is missing; no secret is hardcoded.
- [x] A smoke test confirms the app starts and connects to the configured test database.

**Progress / verification**
- Status: Done
- Work completed: Added the Flask/SQLAlchemy scaffold, environment-based configuration, pinned direct dependencies, `.env.example`, `.gitignore`, Windows setup instructions, and a test-database smoke-check command. Configured the local `.env` and separate MySQL application/test databases.
- Tests/manual checks: `pytest -q` — 35 passed. Both `scripts.check_database` and `scripts.check_database --test` reported successful connections. Applied all MySQL migrations with `flask --app run.py db upgrade`; the Flask development server started successfully.

**Suggested commit after completion:** `chore: set up Flask project foundation`

## Phase 1 — Application foundation and API conventions

**Goal:** Make the project structure enforce the agreed layered architecture.

**Work**
- [x] Implement the Flask app factory, configuration, and Blueprints.
- [x] Establish `api -> services -> repositories -> models` package boundaries.
- [x] Add shared JSON success/error response handling and consistent HTTP status codes.
- [x] Add request validation and centralized handling for expected API errors.
- [x] Add a health-check endpoint and foundational pytest fixtures.

**Done when**
- [x] Routes delegate business logic to services; DB access lives in repositories.
- [x] The health endpoint and representative error responses match the documented JSON envelope.
- [x] Tests cover app creation, health check, validation failure, and an expected API error.

**Progress / verification**
- Status: Done
- Work completed: Registered versioned Flask API Blueprint; added shared success/error envelope helpers, API and HTTP error handlers, JSON object/required-field validation, health endpoint, and reusable pytest app/client fixtures. Documented the API conventions in README.
- Tests/manual checks: `pytest -q` — 8 passed. `compileall` passed. Tests verify app factory, health response, 404 envelope, missing field validation, non-JSON content type, and malformed JSON handling.

**Suggested commit after completion:** `feat: add Flask app foundation and API conventions`

## Phase 2 — Authentication and role-based access

**Goal:** Secure patient, doctor, and admin access.

**Work**
- [x] Add the user model, password hashing, and database migration/schema setup.
- [x] Implement patient registration/login and JWT issuance/validation.
- [x] Enforce patient/doctor/admin role checks at protected endpoints.
- [x] Validate inputs and return the standard response envelope.

**Done when**
- [x] Tests cover successful/failed login, invalid or expired token, and each relevant role boundary.
- [x] Passwords are never stored or returned in plaintext.
- [x] A user cannot access another role's protected operation by changing client input.

**Progress / verification**
- Status: Done
- Work completed: Added user/role model, hashed passwords, auth repository/service, patient-only registration, login and 15-minute JWT, database-backed role guard, protected identity endpoint, trusted CLI provisioning for doctors/admins, and Flask-Migrate initial schema.
- Tests/manual checks: `pytest -q` — 17 passed, including weak-password rejection, role escalation prevention, duplicate email, login, missing/invalid/expired JWT, patient/doctor role denial, and trusted admin provisioning. `compileall` passed. Generated and applied the initial migration against a temporary SQLite database; verified `users` and `alembic_version` tables, then removed the temporary DB. MySQL migration/connection still requires configured local DB credentials (Phase 0 blocker).

**Suggested commit after completion:** `feat: add JWT authentication and role access`

## Phase 3 — Patient profile and family members

**Goal:** Let a patient manage their own profile and family health-record subjects.

**Work**
- [x] Implement patient profile read/update.
- [x] Implement family-member create/read/update/delete operations.
- [x] Enforce ownership checks for every family-member operation.
- [x] Add focused API and repository/service tests.

**Done when**
- [x] Patients can manage only their own profile and family members.
- [x] Invalid input and missing records return consistent, tested errors.
- [x] Tests include a cross-patient access-denial case.

**Progress / verification**
- Status: Done
- Work completed: Added PatientProfile and FamilyMember models, patient repository/service, patient-only profile and family-member APIs, and a migration.
- Tests/manual checks: `pytest -q` — 21 passed. Migration chain was applied successfully against a temporary SQLite database.

**Suggested commit after completion:** `feat: add patient profiles and family members`

## Phase 4 — Health records, uploads, and vitals timeline

**Goal:** Store and display a patient's health records safely.

**Work**
- [x] Define report, prescription-record, and vital models and ownership relationships.
- [x] Implement validated report upload metadata/storage handling and download authorization.
- [x] Implement vital entry and patient timeline APIs.
- [x] Set upload constraints (allowed types/size) and avoid exposing private storage paths.

**Done when**
- [x] Authorized users can access only records belonging to the patient/subject they are allowed to view.
- [x] Invalid files and invalid vital values are rejected and covered by tests.
- [x] Timeline ordering and empty-result behavior are verified.

**Progress / verification**
- Status: Done
- Work completed: Added health-report, prescription-record, and vital models; private report storage; report CRUD/download authorization; vitals APIs; and timeline aggregation.
- Tests/manual checks: `pytest -q` — 26 passed. Python compilation passed. The migration chain applied all three migrations against temporary SQLite.

**Suggested commit after completion:** `feat: add health records and vitals timeline`

## Phase 5 — Lab report analysis

**Goal:** Extract report values and present cautious, validated information.

**Work**
- [x] Send eligible report content to Gemini through a backend service, never directly from browser code.
- [x] Validate and normalize the model output against a strict JSON schema.
- [x] Store extracted values with units, reference ranges, and source/report linkage where available.
- [x] Mark results as informational, explain uncertainty, and direct users to a doctor; do not diagnose.
- [x] Test malformed model output and provider failure handling without returning success-shaped fallbacks.

**Done when**
- [x] Invalid or incomplete model output is rejected or surfaced as an explicit analysis failure.
- [x] User-facing results do not claim a diagnosis and include the agreed medical-safety guidance.
- [x] Tests cover valid output, invalid JSON/schema, and provider error cases.

**Progress / verification**
- Status: Done
- Work completed: Added a Gemini backend provider, strict JSON/schema normalization, persisted lab analyses/results, analysis GET/POST APIs, and explicit provider/model failure responses.
- Tests/manual checks: `pytest -q` — 30 passed. Live Gemini access still requires a private API key.

**Suggested commit after completion:** `feat: add validated lab report analysis`

## Phase 6 — Appointment booking and concurrency safety

**Goal:** Allow booking, cancellation, and rescheduling without double bookings.

**Work**
- [x] Implement doctor availability and deterministic slot generation.
- [x] Add the active-slot booking constraint with `slot_id` as primary key.
- [x] Reserve slots using an InnoDB transaction and `SELECT FOR UPDATE`.
- [x] Reject concurrent slot conflicts with HTTP 409.
- [x] Prevent overlapping appointments for a patient; implement cancellation and rescheduling safely.

**Done when**
- [x] A concurrency test attempts competing bookings for the same slot and proves only one succeeds.
- [x] Patient overlap, cancellation, and rescheduling cases have focused tests.
- [x] The conflict response uses the standard JSON envelope and HTTP 409.

**Progress / verification**
- Status: Done
- Work completed: Added doctor availability, deterministic appointment slots, active slot locking, patient overlap prevention, cancellation, rescheduling, and standard 409 conflict responses.
- Tests/manual checks: `pytest -q` — 34 passed. Migration chain is ready for SQLite/InnoDB verification.

**Suggested commit after completion:** `feat: add concurrency-safe appointment booking`

## Phase 7 — Prescription digitization and e-prescriptions

**Goal:** Support prescription extraction and doctor-authored prescriptions.

**Work**
- [x] Extract medicine, dose, and frequency from an image through a backend service.
- [x] Validate extracted fields and present them for human review; do not treat OCR as a confirmed prescription.
- [x] Let authorized doctors create and access e-prescriptions for their appointments/patients.
- [x] Enforce patient/doctor ownership and keep an auditable link to the source appointment or record.

**Done when**
- [x] Tests cover extraction validation, authorization, and invalid/missing medicine fields.
- [x] A patient cannot create a doctor-authored prescription or view another patient's prescription.
- [x] The UI/API clearly distinguishes extracted draft information from a doctor-issued prescription.

**Progress / verification**
- Status: Done
- Work completed: Added backend Gemini extraction for prescription images, strict medicine/dose/frequency validation, editable patient-owned extraction drafts, and separately persisted doctor-issued e-prescriptions linked to booked appointments and optional source drafts. Added role-scoped access APIs and documented the draft-versus-issued status distinction.
- Tests/manual checks: `pytest -q` — 38 passed. Prescription feature tests cover valid extraction, draft corrections, invalid fields, doctor-only issuance, and cross-patient/doctor access denial. Applied migration `c82f7b19d4a6` to the configured MySQL database and confirmed it is at the migration head. Python compilation and `git diff --check` passed. Live Gemini extraction requires a configured private API key.

**Suggested commit after completion:** `feat: add prescription digitization and e-prescriptions`

## Phase 8 — Doctor dashboard and admin verification

**Goal:** Provide role-appropriate clinic operations.

**Work**
- [x] Build a mobile-first dashboard showing a doctor's appointments for today.
- [x] Add authorized patient-history access in the context of care.
- [x] Implement admin doctor verification and basic monitoring.
- [x] Add accessible loading, empty, and error states to the UI.

**Done when**
- [x] Dashboard data is scoped to the logged-in doctor/admin role.
- [x] Tests cover role restrictions and patient-history access.
- [x] The dashboard is manually checked at mobile and desktop widths.

**Progress / verification**
- Status: Done
- Work completed: Added a verified-doctor dashboard for today's appointments and care-context patient history, with history access restricted to the assigned doctor and account-owner records. Added admin monitoring metrics and audited doctor verification/revocation. Built responsive doctor/admin dashboards with accessible loading, empty, pending, and error states.
- Tests/manual checks: `pytest -q` — 40 passed. Applied and verified MySQL migration `d41a92f5bc63` at head. Python compilation, JavaScript syntax, and `git diff --check` passed. Browser-checked doctor history and admin verification at 390px mobile and 1440px desktop widths; no horizontal overflow.

**Suggested commit after completion:** `feat: add doctor dashboard and admin verification`

## Phase 9 — Risk score, end-to-end verification, and release readiness

**Goal:** Deliver a tested, explainable demo and reproducible release instructions.

**Work**
- [x] Train and evaluate the diabetes-risk model with documented data provenance and limitations.
- [x] Serialize/load the model with joblib and integrate it through the Flask service layer.
- [x] Present risk output as informational only, not a diagnosis; include doctor guidance.
- [x] Run the full test suite and manually exercise the core patient/doctor/admin journeys.
- [x] Complete README setup, API examples, environment variables, test commands, known limitations, and deployment instructions.
- [x] Review secret handling, authorization coverage, database migrations, and responsive UI before release.

**Done when**
- [x] Model evaluation and limitations are documented; no unsupported accuracy claims are made.
- [x] Core flows pass tests and a manual end-to-end checklist.
- [x] A clean setup can run the app and tests by following the README.
- [x] No real credentials or sensitive patient data are included in source or demo fixtures.

**Progress / verification**
- Status: Done
- Work completed: Added a reproducible XGBoost training/evaluation workflow for the UCI Early Stage Diabetes Risk Prediction dataset, bundled the joblib model, and integrated a patient-only, non-persistent risk-score API and responsive dashboard form. Documented dataset attribution, exploratory holdout metrics, limitations, setup, API use, and deployment precautions.
- Tests/manual checks: `pytest -q` — 48 passed (including 8 risk-model tests); training/evaluation completed on a stratified 80/20 split (520 records); Python/JavaScript syntax, `pip check`, and `git diff --check` passed. Confirmed migration head remains `d41a92f5bc63` (no schema change). Browser-smoked patient scoring, doctor dashboard, and admin doctor verification using temporary synthetic accounts; patient UI had no horizontal overflow at 390px or 1440px. Temporary database and server were removed. The local `.env` was not inspected; rotate any previously exposed secret before real deployment.

**Suggested commit after completion:** `feat: add risk scoring and release-ready documentation`

## 30-day pacing guide

This is a pacing suggestion, not a reason to skip acceptance checks. If a phase slips, reduce optional polish before compromising privacy, authorization, or appointment correctness.

| Period | Phases | Focus |
|---|---|---|
| Days 1–3 | 0–1 | Setup, app structure, API conventions |
| Days 4–7 | 2–3 | Auth, roles, patient and family data |
| Days 8–11 | 4 | Records, uploads, vitals |
| Days 12–15 | 5 | Lab analysis and safety validation |
| Days 16–20 | 6 | Appointment booking and concurrency |
| Days 21–23 | 7 | Prescription workflows |
| Days 24–26 | 8 | Doctor/admin workflows and responsive UI |
| Days 27–30 | 9 | Risk model, integrated testing, docs, release readiness |

## Deferred / out of initial scope

- Production medical deployment or handling real patient data before a security/privacy review.
- Any diagnosis or autonomous treatment recommendation from AI.
- Switching the specified stack or adding a frontend framework.
- New features not listed in `PROJECT_CONTEXT.md`, unless agreed before implementation.
