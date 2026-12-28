from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
import psycopg

from app.auth import get_current_user, require_roles
from app.db import get_db
from app.schemas import MedicalRecordCreate, MedicalRecordUpdate

router = APIRouter(prefix="/api/records", tags=["Medical Records"])

STAFF_ROLES = ("admin", "receptionist", "doctor")


@router.get("")
def list_records(
    patient_id: UUID | None = Query(default=None),
    doctor_id: UUID | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    sql = """
        SELECT mr.*,
               pu.full_name AS patient_name, p.patient_code,
               du.full_name AS doctor_name, d.specialty
        FROM medical_records mr
        JOIN patients p ON p.id = mr.patient_id
        LEFT JOIN users pu ON pu.id = p.user_id
        JOIN doctors d ON d.id = mr.doctor_id
        JOIN users du ON du.id = d.user_id
        WHERE 1=1
    """
    params: list = []

    if current_user["role"] == "patient":
        if not current_user.get("patient_id"):
            return []
        sql += " AND mr.patient_id = %s"
        params.append(current_user["patient_id"])
    elif patient_id:
        sql += " AND mr.patient_id = %s"
        params.append(patient_id)

    if doctor_id:
        sql += " AND mr.doctor_id = %s"
        params.append(doctor_id)

    sql += " ORDER BY mr.visit_date DESC"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


@router.get("/{record_id}")
def get_record(
    record_id: UUID,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT mr.*,
                   pu.full_name AS patient_name, p.patient_code,
                   du.full_name AS doctor_name, d.specialty
            FROM medical_records mr
            JOIN patients p ON p.id = mr.patient_id
            LEFT JOIN users pu ON pu.id = p.user_id
            JOIN doctors d ON d.id = mr.doctor_id
            JOIN users du ON du.id = d.user_id
            WHERE mr.id = %s
            """,
            (record_id,),
        )
        record = cur.fetchone()
    if not record:
        raise HTTPException(status_code=404, detail="Medical record not found")
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(record["patient_id"]):
        raise HTTPException(status_code=403, detail="Forbidden")
    return record


@router.post("", status_code=status.HTTP_201_CREATED)
def create_record(
    payload: MedicalRecordCreate,
    current_user: dict = Depends(require_roles("doctor", "admin")),
    conn: psycopg.Connection = Depends(get_db),
):
    doctor_id = payload.doctor_id or current_user.get("doctor_id")
    if not doctor_id:
        raise HTTPException(status_code=400, detail="doctor_id is required when user is not linked to a doctor profile")

    with conn.cursor() as cur:
        cur.execute("SELECT id FROM patients WHERE id = %s", (payload.patient_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Patient not found")
        cur.execute("SELECT id FROM doctors WHERE id = %s", (doctor_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Doctor not found")

        cur.execute(
            """
            INSERT INTO medical_records (
                patient_id, doctor_id, appointment_id, diagnosis, symptoms, prescription, notes, visit_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, COALESCE(%s, NOW()))
            RETURNING *
            """,
            (
                payload.patient_id,
                doctor_id,
                payload.appointment_id,
                payload.diagnosis,
                payload.symptoms,
                payload.prescription,
                payload.notes,
                payload.visit_date,
            ),
        )
        return cur.fetchone()


@router.put("/{record_id}")
def update_record(
    record_id: UUID,
    payload: MedicalRecordUpdate,
    _: dict = Depends(require_roles("doctor", "admin")),
    conn: psycopg.Connection = Depends(get_db),
):
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    sets = ", ".join(f"{k} = %s" for k in fields)
    with conn.cursor() as cur:
        cur.execute(
            f"UPDATE medical_records SET {sets}, updated_at = NOW() WHERE id = %s RETURNING *",
            [*fields.values(), record_id],
        )
        record = cur.fetchone()
    if not record:
        raise HTTPException(status_code=404, detail="Medical record not found")
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: UUID,
    _: dict = Depends(require_roles("admin")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM medical_records WHERE id = %s RETURNING id", (record_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Medical record not found")
