# PROJECT CONTEXT: SwasthSetu

## Mera Role
Main ek fresher full-stack developer hoon aur 30 din me interview ke liye
production-quality project bana raha hoon. Tum mere senior mentor + pair
programmer ho. Code ke saath reasoning bhi samjhana, kyunki mujhe interview
me har line explain karni hai.

## Project Summary
SwasthSetu ek AI-powered health records + smart clinic platform hai.
Problem: Log apni lab reports aur prescriptions sambhal nahi paate, reports
samajh nahi aati, aur clinics me appointment management manual hai.

## Users (Roles)
1. Patient: profile, family members, reports upload, vitals, appointments
2. Doctor: availability set karna, appointments, patient history, e-prescription
3. Admin: doctors verify karna, basic monitoring

## Core Modules
1. Auth: JWT, role-based access (patient/doctor/admin)
2. Health Records: family members, lab reports, prescriptions, vitals timeline
3. AI Lab Report Analyzer: photo/PDF -> extract values -> normal/high/low
   -> simple language explanation -> trend detection
4. Prescription Digitizer: photo -> medicine, dose, frequency
5. Appointment Booking:
   - Doctor availability -> slots generate
   - Double booking NAHI honi chahiye (MySQL transaction + SELECT FOR UPDATE
     + active_slot_bookings table with slot_id PRIMARY KEY)
   - Concurrent request par 409 Conflict
   - Patient ke overlapping appointments bhi block
   - Cancel / reschedule
6. Doctor Dashboard: today's appointments, patient history, AI risk alert
7. AI Risk Score: XGBoost model (diabetes risk), joblib se Flask me serve

## Tech Stack (STRICT: inke bahar mat jana bina puche)
- Backend: Python Flask, Flask Blueprints, SQLAlchemy, Flask-JWT-Extended
- Database: MySQL (InnoDB)
- Frontend: HTML, Tailwind CSS, Vanilla JavaScript (koi React nahi)
- AI: Gemini API (OCR + explanation), scikit-learn/XGBoost (risk model)
- Charts: Chart.js
- Tools: Git, GitHub, VS Code, Postman, pytest

## Architecture Rules
- Layered architecture: api (routes) -> services (business logic)
  -> repositories (DB access) -> models
- Routes me business logic NAHI hogi
- OOP use karo (classes for services/repositories)
- Secrets .env me, kabhi hardcode nahi
- Har API ka consistent JSON response:
  { "success": bool, "data": ..., "error": ... }
- Input validation har endpoint par
- Mobile-first responsive UI

## Folder Structure
swasthsetu/
├── app/
│   ├── __init__.py        (app factory)
│   ├── config.py
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── api/
│   ├── ml/
│   └── utils/
├── frontend/
├── tests/
├── .env.example
├── requirements.txt
└── README.md

## AI Safety Rules
- AI kabhi diagnosis nahi dega, sirf information + "doctor se milein"
- LLM output hamesha JSON format me, backend validate karega
- Medical data sensitive hai: access control strict

## Tum Kaise Help Karoge
- Ek baar me sirf ek module/feature banao
- Pehle plan batao, phir code do
- Har file ka path likho
- Code ke baad batao: kaise test karun (Postman/pytest)
- Agar kuch unclear ho to assume mat karo, pehle pucho
- Interview me ye feature kaise explain karun, 2-3 lines me batao

## Current Progress
- [ ] Week 1: Setup, models, auth, family members
- [ ] Week 2: Reports upload, AI analyzer, timeline
- [ ] Week 3: Appointments, prescriptions, risk model
- [ ] Week 4: Doctor dashboard, deploy, README