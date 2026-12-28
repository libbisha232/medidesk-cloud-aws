from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import check_db_health
from app.routes import appointments, auth, dashboard, doctors, files, patients, records
from app.s3 import check_s3_health

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="MediDesk Cloud clinic management platform connected to PostgreSQL and LocalStack S3/Lambda.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(doctors.router)
app.include_router(appointments.router)
app.include_router(records.router)
app.include_router(dashboard.router)
app.include_router(files.router)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health", tags=["Health"])
def health():
    db_ok = check_db_health()
    s3_ok = check_s3_health()
    return {
        "status": "ok" if (db_ok and s3_ok) else "degraded",
        "postgres": "ok" if db_ok else "unreachable",
        "s3": "ok" if s3_ok else "unreachable",
        "bucket": settings.S3_BUCKET_NAME,
    }
