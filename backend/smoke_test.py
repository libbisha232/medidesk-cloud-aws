"""End-to-end smoke test for the MediDesk Cloud FastAPI backend.

Tests health, auth/login, RBAC, CRUD for patients/doctors/appointments/records,
receptionist dashboard & queue, and LocalStack S3 upload/download/Lambda receipt.
Cleans up all records created during the test.
"""
from datetime import datetime, timezone
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = "http://127.0.0.1:8000"


def req(method: str, path: str, token: str | None = None, body: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = raw
        return e.code, parsed


def multipart_upload(token: str, patient_id: str, category: str, filename: str, content: bytes):
    boundary = f"----MediDesk{uuid.uuid4().hex}"
    parts = []
    for name, value in (("patient_id", patient_id), ("category", category)):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: text/plain\r\n\r\n".encode("utf-8")
        + content
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    body = b"".join(parts)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    }
    r = urllib.request.Request(f"{BASE}/api/files/upload", data=body, headers=headers, method="POST")
    with urllib.request.urlopen(r, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def assert_status(label: str, actual: int, expected: int, detail=None):
    if actual != expected:
        print(f"FAIL [{label}]: expected {expected}, got {actual} -> {detail}")
        sys.exit(1)
    print(f"PASS [{label}]: {actual}")


def main():
    # 1. Health
    code, health = req("GET", "/health")
    assert_status("GET /health", code, 200, health)
    assert health["status"] == "ok", f"Unhealthy: {health}"

    # 2. Login as all 4 seeded roles
    tokens = {}
    users = {}
    for role, email, pw in (
        ("admin", "admin@medidesk.local", "Admin123!"),
        ("receptionist", "reception@medidesk.local", "Reception123!"),
        ("doctor", "dr.amina@medidesk.local", "Doctor123!"),
        ("patient", "patient.sara@medidesk.local", "Patient123!"),
    ):
        code, res = req("POST", "/api/auth/login", body={"email": email, "password": pw})
        assert_status(f"Login {role}", code, 200, res)
        tokens[role] = res["access_token"]
        users[role] = res["user"]

    # 3. RBAC enforcement
    code, _ = req("GET", "/api/patients", token=tokens["patient"])
    assert_status("RBAC patient blocked from /api/patients", code, 403)
    code, _ = req("GET", "/api/dashboard/summary", token=tokens["patient"])
    assert_status("RBAC patient blocked from /api/dashboard/summary", code, 403)
    code, _ = req("GET", "/api/auth/me", token=tokens["patient"])
    assert_status("GET /api/auth/me (patient)", code, 200)

    # 4. Patients CRUD
    code, patients = req("GET", "/api/patients", token=tokens["receptionist"])
    assert_status("List seeded patients", code, 200)
    assert len(patients) >= 3

    code, new_patient = req(
        "POST",
        "/api/patients",
        token=tokens["receptionist"],
        body={"blood_type": "AB+", "allergies": "Dust", "emergency_contact": "Test Contact"},
    )
    assert_status("Create patient", code, 201, new_patient)
    pid = new_patient["id"]

    code, updated_patient = req(
        "PUT", f"/api/patients/{pid}", token=tokens["receptionist"], body={"allergies": "None"}
    )
    assert_status("Update patient", code, 200, updated_patient)
    assert updated_patient["allergies"] == "None"

    # 5. Doctors CRUD
    code, doctors = req("GET", "/api/doctors", token=tokens["patient"])
    assert_status("List seeded doctors", code, 200)
    assert len(doctors) >= 2
    doctor_id = doctors[0]["id"]

    code, new_doc = req(
        "POST",
        "/api/doctors",
        token=tokens["admin"],
        body={
            "full_name": "Dr. Smoke Test",
            "email": f"dr.smoke.{uuid.uuid4().hex[:6]}@medidesk.local",
            "specialty": "Dermatology",
            "room_number": "Room 305",
        },
    )
    assert_status("Create doctor", code, 201, new_doc)
    code, _ = req("PUT", f"/api/doctors/{new_doc['id']}", token=tokens["admin"], body={"room_number": "Room 306"})
    assert_status("Update doctor", code, 200)
    code, _ = req("DELETE", f"/api/doctors/{new_doc['id']}", token=tokens["admin"])
    assert_status("Delete doctor", code, 204)

    # 6. Appointments CRUD + check-in queue number
    now_iso = datetime.now(timezone.utc).isoformat()
    code, appt = req(
        "POST",
        "/api/appointments",
        token=tokens["receptionist"],
        body={"patient_id": pid, "doctor_id": doctor_id, "scheduled_at": now_iso, "reason": "API smoke test"},
    )
    assert_status("Create appointment", code, 201, appt)
    aid = appt["id"]

    code, checked_in = req(
        "PATCH", f"/api/appointments/{aid}/status", token=tokens["receptionist"], body={"status": "checked_in"}
    )
    assert_status("Check-in appointment", code, 200, checked_in)
    assert checked_in["queue_number"] is not None and checked_in["queue_number"] >= 1

    # 7. Dashboard summary & receptionist queue
    code, summary = req("GET", "/api/dashboard/summary", token=tokens["receptionist"])
    assert_status("GET /api/dashboard/summary", code, 200, summary)
    code, queue = req("GET", "/api/dashboard/queue", token=tokens["receptionist"])
    assert_status("GET /api/dashboard/queue", code, 200, queue)
    assert any(item["id"] == aid for item in queue["queue"]), "Checked-in appt missing from queue"

    # 8. Medical Records CRUD + Patient history
    code, rec = req(
        "POST",
        "/api/records",
        token=tokens["doctor"],
        body={
            "patient_id": pid,
            "appointment_id": aid,
            "diagnosis": "Mild seasonal allergy",
            "symptoms": "Sneezing",
            "prescription": "Cetirizine 10mg",
        },
    )
    assert_status("Create medical record", code, 201, rec)
    rid = rec["id"]

    code, history = req("GET", f"/api/patients/{pid}/history", token=tokens["doctor"])
    assert_status("GET /api/patients/{id}/history", code, 200)
    assert len(history["appointments"]) == 1 and len(history["medical_records"]) == 1

    # 9. S3 Upload -> Presigned Download -> Lambda Receipt -> Cleanup
    payload_bytes = b"MediDesk FastAPI S3 + Lambda smoke test lab report"
    code, uploaded = multipart_upload(tokens["receptionist"], pid, "lab_result", "api_smoke_lab.txt", payload_bytes)
    assert_status("POST /api/files/upload", code, 201, uploaded)
    fid = uploaded["id"]

    code, dl = req("GET", f"/api/files/{fid}/download", token=tokens["receptionist"])
    assert_status("GET /api/files/{id}/download", code, 200, dl)
    with urllib.request.urlopen(dl["download_url"], timeout=10) as resp:
        downloaded = resp.read()
    assert downloaded == payload_bytes, "Downloaded bytes mismatch!"
    print("PASS [Presigned S3 download verified]: bytes match")

    receipt_data = None
    for _ in range(10):
        code, receipt_res = req("GET", f"/api/files/{fid}/receipt", token=tokens["receptionist"])
        if code == 200 and receipt_res.get("status") == "processed":
            receipt_data = receipt_res
            break
        time.sleep(1.5)
    assert receipt_data is not None, "Lambda receipt was not generated in time"
    print(f"PASS [Lambda receipt verified]: {receipt_data['processed_key']}")

    # 10. Cleanup created test records
    code, _ = req("DELETE", f"/api/files/{fid}", token=tokens["admin"])
    assert_status("Delete file (S3 + DB)", code, 204)
    code, _ = req("DELETE", f"/api/records/{rid}", token=tokens["admin"])
    assert_status("Delete medical record", code, 204)
    code, _ = req("DELETE", f"/api/appointments/{aid}", token=tokens["admin"])
    assert_status("Delete appointment", code, 204)
    code, _ = req("DELETE", f"/api/patients/{pid}", token=tokens["admin"])
    assert_status("Delete patient", code, 204)

    print("\nALL END-TO-END TESTS PASSED!")


if __name__ == "__main__":
    main()
