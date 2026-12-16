from fastapi import FastAPI
from database import get_db_connection
from auth.register import router as auth_router
from auth.login import router as login_router
from app.appointments.routes import router as appointments_router
from app.medical_records.records_routes import router as records_router
from app.doctors.doctors_routes import router as doctors_router
from fastapi import Depends
from auth.security import get_current_user
from fastapi import Depends
from auth.security import get_current_user
from auth.security import require_role

app = FastAPI(title="Clinic Appointment API")
app.include_router(auth_router)
app.include_router(login_router)
app.include_router(appointments_router)
app.include_router(records_router)
app.include_router(doctors_router)

@app.get("/")
def home():
    return {
        "message": "Clinic Backend is running"
    }


@app.get("/test-db")
def test_database():
    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM Doctors")
        doctors_count = cursor.fetchone()[0]

        return {
            "database": "Connected",
            "doctors_count": doctors_count
        }

    finally:
        connection.close()

@app.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return current_user

@app.get("/specialties")
def get_specialties():

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT specialty_id, specialty_name
            FROM Specialties
            ORDER BY specialty_name
        """)

        specialties = cursor.fetchall()

        return {
            "specialties": [
                dict(specialty) for specialty in specialties
            ]
        }

    finally:
        connection.close()
@app.get("/patient/dashboard")
def patient_dashboard(
    current_user: dict = Depends(require_role("Patient"))
):
    return {
        "message": "Welcome to Patient Dashboard",
        "user": current_user["name"]
    }


@app.get("/doctor/dashboard")
def doctor_dashboard(
    current_user: dict = Depends(require_role("Doctor"))
):
    return {
        "message": "Welcome to Doctor Dashboard",
        "user": current_user["name"]
    }
# Small profile endpoint used by the web frontend to resolve the logged-in
# patient's/doctor's clinic record ID without exposing other users' records.
@app.get("/my-profile")
def my_clinic_profile(current_user: dict = Depends(get_current_user)):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        if current_user["role"] == "Patient":
            cursor.execute("SELECT patient_id, phone, date_of_birth, gender FROM Patients WHERE user_id = ?", (current_user["user_id"],))
            row = cursor.fetchone()
            return {"role": "Patient", "profile": dict(row) if row else None}
        if current_user["role"] == "Doctor":
            cursor.execute("SELECT doctor_id, phone, specialty_id FROM Doctors WHERE user_id = ?", (current_user["user_id"],))
            row = cursor.fetchone()
            return {"role": "Doctor", "profile": dict(row) if row else None}
        return {"role": current_user["role"], "profile": None}
    finally:
        connection.close()

# Serve the frontend from the same FastAPI origin so API requests need no CORS setup.
from fastapi.staticfiles import StaticFiles
from pathlib import Path
app.mount("/", StaticFiles(directory=Path(__file__).parent / "frontend", html=True), name="frontend")
