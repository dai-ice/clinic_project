
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from database import get_db_connection

from auth.register import router as auth_router
from auth.login import router as login_router
from auth.security import get_current_user, require_role

from app.appointments.routes import router as appointments_router
from app.medical_records.records_routes import router as records_router
from app.doctors.doctors_routes import router as doctors_router


app = FastAPI(title="Clinic Appointment API")


# Register API routers
app.include_router(auth_router)
app.include_router(login_router)
app.include_router(appointments_router)
app.include_router(records_router)
app.include_router(doctors_router)


# Frontend homepage
FRONTEND_DIR = Path(__file__).parent / "frontend"


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


# Test database connection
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


# Get logged-in user
@app.get("/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return current_user


# Get specialties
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


# Patient dashboard
@app.get("/patient/dashboard")
def patient_dashboard(
    current_user: dict = Depends(require_role("Patient"))
):
    return {
        "message": "Welcome to Patient Dashboard",
        "user": current_user["name"]
    }


# Doctor dashboard
@app.get("/doctor/dashboard")
def doctor_dashboard(
    current_user: dict = Depends(require_role("Doctor"))
):
    return {
        "message": "Welcome to Doctor Dashboard",
        "user": current_user["name"]
    }


# Get patient's or doctor's clinic profile
@app.get("/my-profile")
def my_clinic_profile(
    current_user: dict = Depends(get_current_user)
):
    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        if current_user["role"] == "Patient":

            cursor.execute(
                """
                SELECT patient_id, phone, date_of_birth, gender
                FROM Patients
                WHERE user_id = ?
                """,
                (current_user["user_id"],)
            )

            row = cursor.fetchone()

            return {
                "role": "Patient",
                "profile": dict(row) if row else None
            }

        if current_user["role"] == "Doctor":

            cursor.execute(
                """
                SELECT doctor_id, phone, specialty_id
                FROM Doctors
                WHERE user_id = ?
                """,
                (current_user["user_id"],)
            )

            row = cursor.fetchone()

            return {
                "role": "Doctor",
                "profile": dict(row) if row else None
            }

        return {
            "role": current_user["role"],
            "profile": None
        }

    finally:
        connection.close()

@app.get("/health")
def health_check():
    return {"status": "ok"}
# Serve frontend files (HTML, CSS, JavaScript)
app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)
