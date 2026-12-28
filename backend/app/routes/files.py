from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
import psycopg

from app.auth import get_current_user, require_roles
from app.config import settings
from app.db import get_db
from app.s3 import (
    delete_object_if_exists,
    generate_presigned_download_url,
    get_json_object_if_exists,
    sanitize_filename,
    upload_bytes,
)
from app.schemas import FileCategory

router = APIRouter(prefix="/api/files", tags=["Files (S3 & Lambda)"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
STAFF_ROLES = ("admin", "receptionist", "doctor")


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_file(
    patient_id: UUID = Form(...),
    category: FileCategory = Form(default="other"),
    record_id: UUID | None = Form(default=None),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(patient_id):
        raise HTTPException(status_code=403, detail="Patients can only upload files to their own profile")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 15 MB limit")

    with conn.cursor() as cur:
        cur.execute("SELECT id FROM patients WHERE id = %s", (patient_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Patient not found")
        if record_id is not None:
            cur.execute("SELECT id FROM medical_records WHERE id = %s", (record_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Medical record not found")

    original_name = file.filename or "upload.bin"
    safe_name = f"{uuid4().hex[:10]}_{sanitize_filename(original_name)}"
    s3_key = f"uploads/{safe_name}"
    processed_key = f"processed/{safe_name}.receipt.json"
    content_type = file.content_type or "application/octet-stream"

    upload_bytes(s3_key, data, content_type)

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO uploaded_files (
                patient_id, record_id, uploaded_by, s3_bucket, s3_key, processed_key,
                original_name, content_type, size_bytes, category
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                patient_id,
                record_id,
                current_user["id"],
                settings.S3_BUCKET_NAME,
                s3_key,
                processed_key,
                original_name,
                content_type,
                len(data),
                category,
            ),
        )
        row = cur.fetchone()
    return row


@router.get("")
def list_files(
    patient_id: UUID | None = Query(default=None),
    record_id: UUID | None = Query(default=None),
    category: FileCategory | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    sql = "SELECT * FROM uploaded_files WHERE 1=1"
    params: list = []

    if current_user["role"] == "patient":
        if not current_user.get("patient_id"):
            return []
        sql += " AND patient_id = %s"
        params.append(current_user["patient_id"])
    elif patient_id:
        sql += " AND patient_id = %s"
        params.append(patient_id)

    if record_id:
        sql += " AND record_id = %s"
        params.append(record_id)
    if category:
        sql += " AND category = %s"
        params.append(category)

    sql += " ORDER BY created_at DESC"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


@router.get("/{file_id}/download")
def download_file_url(
    file_id: UUID,
    expires_in: int = Query(default=300, ge=30, le=3600),
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM uploaded_files WHERE id = %s", (file_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(row["patient_id"]):
        raise HTTPException(status_code=403, detail="Forbidden")

    url = generate_presigned_download_url(row["s3_key"], expires_in=expires_in)
    return {
        "file_id": row["id"],
        "original_name": row["original_name"],
        "s3_key": row["s3_key"],
        "expires_in": expires_in,
        "download_url": url,
    }


@router.get("/{file_id}/receipt")
def get_processing_receipt(
    file_id: UUID,
    current_user: dict = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM uploaded_files WHERE id = %s", (file_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    if current_user["role"] == "patient" and str(current_user.get("patient_id")) != str(row["patient_id"]):
        raise HTTPException(status_code=403, detail="Forbidden")

    receipt = get_json_object_if_exists(row["processed_key"]) if row["processed_key"] else None
    if receipt is None:
        return {"status": "pending", "processed_key": row["processed_key"], "receipt": None}
    return {"status": "processed", "processed_key": row["processed_key"], "receipt": receipt}


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    file_id: UUID,
    _: dict = Depends(require_roles(*STAFF_ROLES)),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM uploaded_files WHERE id = %s RETURNING s3_key, processed_key", (file_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    delete_object_if_exists(row["s3_key"])
    if row["processed_key"]:
        delete_object_if_exists(row["processed_key"])
