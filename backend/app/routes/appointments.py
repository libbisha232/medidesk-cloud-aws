from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
import psycopg

from app.auth import get_current_user, require_roles
from app.db import get_db
from app.schemas import AppointmentCreate, AppointmentStatusUpdate, AppointmentUpdate

router = APIRouter(prefix="/api/appointments", tags=["Appointments"])

STAFF_ROLES = ("admin", "receptionist", "doctor")


def _next_queue_number(cur: psycopg.Cursor, appt_date: date) -> int:
    cur.execute(
        """
        SELECT COALESCE(MAX(queue_number), 0) + 1 AS next_num
        FROM appointments
        WHERE scheduled_at::date = %s
        """,
        (appt_date,),
    )
    return cur.fetchone()["next_num"]


@router.get("")
def list_appointments(
    patient_id: UUID | None = Query(default=None),
    doctor_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    day: date | None = Query(default=None, description="Filter by YYYY-MM-DD"),
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    sql = """
        SELECT a.*,
               pu.full_name AS patient_name, p.patient_code,
               du.full_name AS doctor_name, d.specialty, d.room_number
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        LEFT JOIN users pu ON pu.id = p.user_id
        JOIN doctors d ON d.id = a.doctor_id
        JOIN users du ON du.id = d.user_id
        WHERE 1=1
    """
    params: list = []

    if current_user["role"] == "patient":
        if not current_user.get("patient_id"):
            return []
        sql += " AND a.patient_id = %s"
        params.append(current_user["patient_id"])
    elif patient_id:
        sql += " AND a.patient_id = %s"
        params.append(patient_id)

    if doctor_id:
        sql += " AND a.doctor_id = %s"
        params.append(doctor_id)
    if status_filter:
        sql += " AND a.status = %s"
        params.append(status_filter)
    if day:
        sql += " AND a.scheduled_at::date = %s"
        params.append(day)

    sql += " ORDER BY a.scheduled_at ASC"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


@router.get("/{appointment_id}")
def get_appointment(
    appointment_id: UUID,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT a.*,
                   pu.full_name AS patient_name, p.patient_code,
                   du.full_name AS doctor_name, d.specialty, d.room_number
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            LEFT JOIN users pu ON pu.id = p.user_id
            JOIN doctors d ON d.id = a.doctor_id
            JOIN users du ON du.id = d.user_id
            WHERE a.id = %s
            """,
            (appointment_id,),
        )
        appt = cur.fetchone()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(appt["patient_id"]):
        raise HTTPException(status_code=403, detail="Forbidden")
    return appt


@router.post("", status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(payload.patient_id):
        raise HTTPException(status_code=403, detail="Patients can only book for themselves")
    if current_user["role"] not in (*STAFF_ROLES, "patient"):
        raise HTTPException(status_code=403, detail="Forbidden")

    with conn.cursor() as cur:
        cur.execute("SELECT id FROM patients WHERE id = %s", (payload.patient_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Patient not found")
        cur.execute("SELECT id FROM doctors WHERE id = %s", (payload.doctor_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Doctor not found")

        cur.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, scheduled_at, duration_min, reason, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                payload.patient_id,
                payload.doctor_id,
                payload.scheduled_at,
                payload.duration_min,
                payload.reason,
                current_user["id"],
            ),
        )
        return cur.fetchone()


@router.put("/{appointment_id}")
def update_appointment(
    appointment_id: UUID,
    payload: AppointmentUpdate,
    _: dict = Depends(require_roles(*STAFF_ROLES)),
    conn: psycopg.Connection = Depends(get_db),
):
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    with conn.cursor() as cur:
        cur.execute("SELECT * FROM appointments WHERE id = %s", (appointment_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Appointment not found")

        if fields.get("status") == "checked_in" and not existing["queue_number"] and "queue_number" not in fields:
            target_dt = fields.get("scheduled_at", existing["scheduled_at"])
            fields["queue_number"] = _next_queue_number(cur, target_dt.date())

        sets = ", ".join(f"{k} = %s" for k in fields)
        cur.execute(
            f"UPDATE appointments SET {sets}, updated_at = NOW() WHERE id = %s RETURNING *",
            [*fields.values(), appointment_id],
        )
        return cur.fetchone()


@router.patch("/{appointment_id}/status")
def update_appointment_status(
    appointment_id: UUID,
    payload: AppointmentStatusUpdate,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM appointments WHERE id = %s", (appointment_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Appointment not found")

        if current_user["role"] == "patient":
            if str(current_user.get("patient_id")) != str(existing["patient_id"]) or payload.status != "cancelled":
                raise HTTPException(status_code=403, detail="Patients can only cancel their own appointments")

        queue_number = existing["queue_number"]
        if payload.status == "checked_in" and not queue_number:
            queue_number = _next_queue_number(cur, existing["scheduled_at"].date())

        cur.execute(
            """
            UPDATE appointments
            SET status = %s, queue_number = %s, updated_at = NOW()
            WHERE id = %s
            RETURNING *
            """,
            (payload.status, queue_number, appointment_id),
        )
        return cur.fetchone()


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appointment(
    appointment_id: UUID,
    _: dict = Depends(require_roles("admin", "receptionist")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM appointments WHERE id = %s RETURNING id", (appointment_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Appointment not found")
