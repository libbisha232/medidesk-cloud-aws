from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, status
import psycopg

from app.auth import get_current_user, require_roles
from app.db import get_db
from app.schemas import PatientCreate, PatientUpdate

router = APIRouter(prefix="/api/patients", tags=["Patients"])

STAFF_ROLES = ("admin", "receptionist", "doctor")


def _can_access_patient(user: dict, patient_id: UUID) -> bool:
    if user["role"] in STAFF_ROLES:
        return True
    return str(user.get("patient_id")) == str(patient_id)


@router.get("")
def list_patients(
    q: str | None = Query(default=None, description="Search by name, email, or patient code"),
    _: dict = Depends(require_roles(*STAFF_ROLES)),
    conn: psycopg.Connection = Depends(get_db),
):
    sql = """
        SELECT p.*, u.full_name, u.email, u.phone
        FROM patients p
        LEFT JOIN users u ON u.id = p.user_id
    """
    params: list = []
    if q:
        sql += " WHERE p.patient_code ILIKE %s OR u.full_name ILIKE %s OR u.email ILIKE %s"
        pattern = f"%{q}%"
        params.extend([pattern, pattern, pattern])
    sql += " ORDER BY p.created_at DESC"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


@router.get("/{patient_id}")
def get_patient(
    patient_id: UUID,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if not _can_access_patient(current_user, patient_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT p.*, u.full_name, u.email, u.phone
            FROM patients p
            LEFT JOIN users u ON u.id = p.user_id
            WHERE p.id = %s
            """,
            (patient_id,),
        )
        patient = cur.fetchone()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get("/{patient_id}/history")
def get_patient_history(
    patient_id: UUID,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if not _can_access_patient(current_user, patient_id):
        raise HTTPException(status_code=403, detail="Forbidden")
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT p.*, u.full_name, u.email, u.phone
            FROM patients p
            LEFT JOIN users u ON u.id = p.user_id
            WHERE p.id = %s
            """,
            (patient_id,),
        )
        patient = cur.fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")

        cur.execute(
            """
            SELECT a.*, du.full_name AS doctor_name, d.specialty
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            JOIN users du ON du.id = d.user_id
            WHERE a.patient_id = %s
            ORDER BY a.scheduled_at DESC
            """,
            (patient_id,),
        )
        appointments = cur.fetchall()

        cur.execute(
            """
            SELECT mr.*, du.full_name AS doctor_name, d.specialty
            FROM medical_records mr
            JOIN doctors d ON d.id = mr.doctor_id
            JOIN users du ON du.id = d.user_id
            WHERE mr.patient_id = %s
            ORDER BY mr.visit_date DESC
            """,
            (patient_id,),
        )
        records = cur.fetchall()

        cur.execute(
            """
            SELECT id, patient_id, record_id, s3_bucket, s3_key, processed_key,
                   original_name, content_type, size_bytes, category, created_at
            FROM uploaded_files
            WHERE patient_id = %s
            ORDER BY created_at DESC
            """,
            (patient_id,),
        )
        files = cur.fetchall()

    return {
        "patient": patient,
        "appointments": appointments,
        "medical_records": records,
        "uploaded_files": files,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    _: dict = Depends(require_roles("admin", "receptionist")),
    conn: psycopg.Connection = Depends(get_db),
):
    code = payload.patient_code or f"PAT-{uuid4().hex[:6].upper()}"
    user_id = payload.user_id

    with conn.cursor() as cur:
        if user_id is None and payload.email and payload.full_name:
            cur.execute("SELECT id FROM users WHERE email = %s", (payload.email.strip().lower(),))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="Email is already registered")
            cur.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role, phone)
                VALUES (%s, %s, crypt(%s, gen_salt('bf')), 'patient', %s)
                RETURNING id
                """,
                (payload.full_name.strip(), payload.email.strip().lower(), uuid4().hex, payload.phone),
            )
            user_id = cur.fetchone()["id"]

        cur.execute(
            """
            INSERT INTO patients (user_id, patient_code, date_of_birth, sex, blood_type, allergies, emergency_contact)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                user_id,
                code,
                payload.date_of_birth,
                payload.sex,
                payload.blood_type,
                payload.allergies,
                payload.emergency_contact,
            ),
        )
        patient = cur.fetchone()
    return patient


@router.put("/{patient_id}")
def update_patient(
    patient_id: UUID,
    payload: PatientUpdate,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if current_user["role"] not in ("admin", "receptionist") and str(current_user.get("patient_id")) != str(patient_id):
        raise HTTPException(status_code=403, detail="Forbidden")

    fields = payload.model_dump(exclude_unset=True)
    user_fields = {k: fields.pop(k) for k in ("full_name", "phone") if k in fields}

    with conn.cursor() as cur:
        cur.execute("SELECT id, user_id FROM patients WHERE id = %s", (patient_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Patient not found")

        if user_fields and existing["user_id"]:
            sets = ", ".join(f"{k} = %s" for k in user_fields)
            cur.execute(
                f"UPDATE users SET {sets}, updated_at = NOW() WHERE id = %s",
                [*user_fields.values(), existing["user_id"]],
            )

        if fields:
            sets = ", ".join(f"{k} = %s" for k in fields)
            cur.execute(
                f"UPDATE patients SET {sets}, updated_at = NOW() WHERE id = %s",
                [*fields.values(), patient_id],
            )

        cur.execute(
            """
            SELECT p.*, u.full_name, u.email, u.phone
            FROM patients p
            LEFT JOIN users u ON u.id = p.user_id
            WHERE p.id = %s
            """,
            (patient_id,),
        )
        return cur.fetchone()


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(
    patient_id: UUID,
    _: dict = Depends(require_roles("admin", "receptionist")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM patients WHERE id = %s RETURNING id", (patient_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Patient not found")
