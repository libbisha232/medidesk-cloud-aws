from datetime import date
from fastapi import APIRouter, Depends, Query
import psycopg

from app.auth import require_roles
from app.db import get_db

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Queue"])

STAFF_ROLES = ("admin", "receptionist", "doctor")


@router.get("/summary")
def dashboard_summary(
    day: date | None = Query(default=None, description="Defaults to today (UTC)"),
    _: dict = Depends(require_roles(*STAFF_ROLES)),
    conn: psycopg.Connection = Depends(get_db),
):
    target_day = day or date.today()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS count FROM patients")
        total_patients = cur.fetchone()["count"]

        cur.execute("SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE is_available) AS available FROM doctors")
        doctors_stats = cur.fetchone()

        cur.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM appointments
            WHERE scheduled_at::date = %s
            GROUP BY status
            """,
            (target_day,),
        )
        status_counts = {row["status"]: row["count"] for row in cur.fetchall()}

        cur.execute("SELECT COUNT(*) AS count FROM medical_records")
        total_records = cur.fetchone()["count"]

        cur.execute("SELECT COUNT(*) AS count FROM uploaded_files")
        total_files = cur.fetchone()["count"]

    return {
        "date": str(target_day),
        "total_patients": total_patients,
        "doctors_total": doctors_stats["total"],
        "doctors_available": doctors_stats["available"],
        "appointments_today": sum(status_counts.values()),
        "appointments_by_status": {
            "scheduled": status_counts.get("scheduled", 0),
            "checked_in": status_counts.get("checked_in", 0),
            "completed": status_counts.get("completed", 0),
            "cancelled": status_counts.get("cancelled", 0),
            "no_show": status_counts.get("no_show", 0),
        },
        "total_medical_records": total_records,
        "total_uploaded_files": total_files,
    }


@router.get("/queue")
def receptionist_queue(
    day: date | None = Query(default=None, description="Defaults to today"),
    _: dict = Depends(require_roles(*STAFF_ROLES)),
    conn: psycopg.Connection = Depends(get_db),
):
    target_day = day or date.today()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT a.id, a.queue_number, a.status, a.scheduled_at, a.duration_min, a.reason,
                   p.id AS patient_id, p.patient_code, pu.full_name AS patient_name,
                   d.id AS doctor_id, du.full_name AS doctor_name, d.specialty, d.room_number
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            LEFT JOIN users pu ON pu.id = p.user_id
            JOIN doctors d ON d.id = a.doctor_id
            JOIN users du ON du.id = d.user_id
            WHERE a.scheduled_at::date = %s
              AND a.status IN ('checked_in', 'scheduled')
            ORDER BY
              CASE a.status WHEN 'checked_in' THEN 0 ELSE 1 END,
              a.queue_number ASC NULLS LAST,
              a.scheduled_at ASC
            """,
            (target_day,),
        )
        items = cur.fetchall()
    return {"date": str(target_day), "waiting_count": len(items), "queue": items}
