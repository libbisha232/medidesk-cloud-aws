from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
import psycopg

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.db import get_db
from app.schemas import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, conn: psycopg.Connection = Depends(get_db)):
    email = payload.email.strip().lower()
    pw_hash = hash_password(payload.password)
    patient_code = f"PAT-{uuid4().hex[:6].upper()}"

    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            raise HTTPException(status_code=409, detail="Email is already registered")

        cur.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, phone)
            VALUES (%s, %s, %s, 'patient', %s)
            RETURNING id, full_name, email, role, phone, is_active, created_at
            """,
            (payload.full_name.strip(), email, pw_hash, payload.phone),
        )
        user = cur.fetchone()

        cur.execute(
            """
            INSERT INTO patients (user_id, patient_code, date_of_birth, sex, blood_type, allergies, emergency_contact)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id, patient_code
            """,
            (
                user["id"],
                patient_code,
                payload.date_of_birth,
                payload.sex,
                payload.blood_type,
                payload.allergies,
                payload.emergency_contact,
            ),
        )
        patient = cur.fetchone()

    token = create_access_token(user["id"], user["email"], user["role"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {**user, "patient_id": patient["id"], "patient_code": patient["patient_code"]},
    }


@router.post("/login")
def login(payload: LoginRequest, conn: psycopg.Connection = Depends(get_db)):
    email = payload.email.strip().lower()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.full_name, u.email, u.password_hash, u.role, u.phone, u.is_active,
                   p.id AS patient_id, d.id AS doctor_id
            FROM users u
            LEFT JOIN patients p ON p.user_id = u.id
            LEFT JOIN doctors d ON d.user_id = u.id
            WHERE u.email = %s
            """,
            (email,),
        )
        user = cur.fetchone()

    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user["is_active"]:
        raise HTTPException(status_code=403, detail="User account is inactive")

    token = create_access_token(user["id"], user["email"], user["role"])
    user.pop("password_hash", None)
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user
