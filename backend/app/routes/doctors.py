from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, status
import psycopg

from app.auth import get_current_user, hash_password, require_roles
from app.db import get_db
from app.schemas import DoctorCreate, DoctorUpdate

router = APIRouter(prefix="/api/doctors", tags=["Doctors"])


@router.get("")
def list_doctors(
    specialty: str | None = Query(default=None),
    available_only: bool = Query(default=False),
    _: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    sql = """
        SELECT d.*, u.full_name, u.email, u.phone
        FROM doctors d
        JOIN users u ON u.id = d.user_id
        WHERE 1=1
    """
    params: list = []
    if specialty:
        sql += " AND d.specialty ILIKE %s"
        params.append(f"%{specialty}%")
    if available_only:
        sql += " AND d.is_available = TRUE"
    sql += " ORDER BY u.full_name ASC"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


@router.get("/{doctor_id}")
def get_doctor(
    doctor_id: UUID,
    _: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT d.*, u.full_name, u.email, u.phone
            FROM doctors d
            JOIN users u ON u.id = d.user_id
            WHERE d.id = %s
            """,
            (doctor_id,),
        )
        doctor = cur.fetchone()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor


@router.post("", status_code=status.HTTP_201_CREATED)
def create_doctor(
    payload: DoctorCreate,
    _: dict = Depends(require_roles("admin")),
    conn: psycopg.Connection = Depends(get_db),
):
    user_id = payload.user_id
    with conn.cursor() as cur:
        if user_id is None:
            if not (payload.full_name and payload.email):
                raise HTTPException(
                    status_code=400,
                    detail="Provide either user_id or both full_name and email",
                )
            email = payload.email.strip().lower()
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="Email is already registered")
            pw_hash = hash_password(payload.password or uuid4().hex)
            cur.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role, phone)
                VALUES (%s, %s, %s, 'doctor', %s)
                RETURNING id
                """,
                (payload.full_name.strip(), email, pw_hash, payload.phone),
            )
            user_id = cur.fetchone()["id"]

        cur.execute(
            """
            INSERT INTO doctors (user_id, specialty, license_number, room_number, is_available)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (user_id, payload.specialty, payload.license_number, payload.room_number, payload.is_available),
        )
        doctor_id = cur.fetchone()["id"]
        cur.execute(
            """
            SELECT d.*, u.full_name, u.email, u.phone
            FROM doctors d
            JOIN users u ON u.id = d.user_id
            WHERE d.id = %s
            """,
            (doctor_id,),
        )
        return cur.fetchone()


@router.put("/{doctor_id}")
def update_doctor(
    doctor_id: UUID,
    payload: DoctorUpdate,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if current_user["role"] != "admin" and str(current_user.get("doctor_id")) != str(doctor_id):
        raise HTTPException(status_code=403, detail="Forbidden")

    fields = payload.model_dump(exclude_unset=True)
    user_fields = {k: fields.pop(k) for k in ("full_name", "phone") if k in fields}

    with conn.cursor() as cur:
        cur.execute("SELECT id, user_id FROM doctors WHERE id = %s", (doctor_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Doctor not found")

        if user_fields:
            sets = ", ".join(f"{k} = %s" for k in user_fields)
            cur.execute(
                f"UPDATE users SET {sets}, updated_at = NOW() WHERE id = %s",
                [*user_fields.values(), existing["user_id"]],
            )

        if fields:
            sets = ", ".join(f"{k} = %s" for k in fields)
            cur.execute(
                f"UPDATE doctors SET {sets}, updated_at = NOW() WHERE id = %s",
                [*fields.values(), doctor_id],
            )

        cur.execute(
            """
            SELECT d.*, u.full_name, u.email, u.phone
            FROM doctors d
            JOIN users u ON u.id = d.user_id
            WHERE d.id = %s
            """,
            (doctor_id,),
        )
        return cur.fetchone()


@router.delete("/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_doctor(
    doctor_id: UUID,
    _: dict = Depends(require_roles("admin")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        try:
            cur.execute("DELETE FROM doctors WHERE id = %s RETURNING id", (doctor_id,))
        except psycopg.errors.ForeignKeyViolation:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete doctor with existing appointments or medical records",
            )
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Doctor not found")
