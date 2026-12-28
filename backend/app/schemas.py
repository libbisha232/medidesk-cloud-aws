from datetime import date, datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field

UserRole = Literal["patient", "receptionist", "doctor", "admin"]
AppointmentStatus = Literal["scheduled", "checked_in", "completed", "cancelled", "no_show"]
FileCategory = Literal["lab_result", "prescription", "imaging", "profile_photo", "id_document", "other"]


# --- Auth ---
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=6, max_length=128)
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)
    blood_type: str | None = Field(default=None, max_length=5)
    allergies: str | None = None
    emergency_contact: str | None = Field(default=None, max_length=150)


class LoginRequest(BaseModel):
    email: str
    password: str


# --- Patients ---
class PatientCreate(BaseModel):
    user_id: UUID | None = None
    patient_code: str | None = Field(default=None, max_length=30)
    full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=180)
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)
    blood_type: str | None = Field(default=None, max_length=5)
    allergies: str | None = None
    emergency_contact: str | None = Field(default=None, max_length=150)


class PatientUpdate(BaseModel):
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)
    blood_type: str | None = Field(default=None, max_length=5)
    allergies: str | None = None
    emergency_contact: str | None = Field(default=None, max_length=150)
    full_name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=30)


# --- Doctors ---
class DoctorCreate(BaseModel):
    user_id: UUID | None = None
    full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=180)
    password: str | None = Field(default=None, min_length=6, max_length=128)
    phone: str | None = Field(default=None, max_length=30)
    specialty: str = Field(min_length=2, max_length=100)
    license_number: str | None = Field(default=None, max_length=60)
    room_number: str | None = Field(default=None, max_length=20)
    is_available: bool = True


class DoctorUpdate(BaseModel):
    specialty: str | None = Field(default=None, max_length=100)
    license_number: str | None = Field(default=None, max_length=60)
    room_number: str | None = Field(default=None, max_length=20)
    is_available: bool | None = None
    full_name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=30)


# --- Appointments ---
class AppointmentCreate(BaseModel):
    patient_id: UUID
    doctor_id: UUID
    scheduled_at: datetime
    duration_min: int = Field(default=30, gt=0, le=240)
    reason: str | None = None


class AppointmentUpdate(BaseModel):
    doctor_id: UUID | None = None
    scheduled_at: datetime | None = None
    duration_min: int | None = Field(default=None, gt=0, le=240)
    status: AppointmentStatus | None = None
    reason: str | None = None
    queue_number: int | None = Field(default=None, gt=0)


class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus


# --- Medical Records ---
class MedicalRecordCreate(BaseModel):
    patient_id: UUID
    doctor_id: UUID | None = None
    appointment_id: UUID | None = None
    diagnosis: str = Field(min_length=1)
    symptoms: str | None = None
    prescription: str | None = None
    notes: str | None = None
    visit_date: datetime | None = None


class MedicalRecordUpdate(BaseModel):
    diagnosis: str | None = Field(default=None, min_length=1)
    symptoms: str | None = None
    prescription: str | None = None
    notes: str | None = None
    visit_date: datetime | None = None
