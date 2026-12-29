# MediDesk Cloud

MediDesk Cloud is a Track A clinic-management project for patient booking,
front-desk queue management, electronic patient records, role-based
administration, file storage, and AWS LocalStack simulation.

The system includes a web interface, a FastAPI backend, PostgreSQL 16, LocalStack
AWS services, and an optional Kotlin Android client (`MediDesk-Cloud-debug.apk`).

- **Repository:** https://github.com/libbisha232/medidesk-cloud-aws
- **Course:** Cloud Computing — Department of Information Systems

---

## Overall Architecture

```text
┌──────────────────────────────────────────────────────────┐
│                    MediDesk Client Applications          │
│                                                          │
│  Web Application             Android Kotlin Application  │
│  HTML · CSS · JavaScript     Kotlin · Retrofit · OkHttp  │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTP / REST API
                             │ JWT bearer authentication
                             ▼
┌──────────────────────────────────────────────────────────┐
│                 MediDesk Backend REST API                │
│                    Python · FastAPI                      │
│                                                          │
│  Authentication · Role authorization · Business logic    │
│  Patient · Doctor · Appointment · Record · File CRUD     │
└───────────────┬─────────────────────────┬────────────────┘
                │                         │
                │ SQL (psycopg 3)         │ S3 API (boto3)
                ▼                         ▼
┌──────────────────────────┐  ┌────────────────────────────┐
│       PostgreSQL 16      │  │        LocalStack S3       │
│        (Docker RDS)      │  │                            │
│ Users                    │  │ uploads/   processed/      │
│ Patients                 │  │ Clinic files and documents │
│ Doctors                  │  │ Presigned download URLs    │
│ Appointments             │  └──────────────┬─────────────┘
│ Medical records          │                 │ ObjectCreated
│ Uploaded-file metadata   │                 ▼
└──────────────────────────┘  ┌────────────────────────────┐
                              │          Lambda            │
                              │ medidesk-upload-processor  │
                              │ Receipt JSON creation      │
                              └──────────────┬─────────────┘
                                             │
                                             ▼
                              ┌────────────────────────────┐
                              │      CloudWatch Logs       │
                              │   Lambda execution logs    │
                              └────────────────────────────┘

Supporting AWS simulation:
┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐
│ EC2          │  │ EBS          │  │ IAM                    │
│ API host     │  │ Volume and   │  │ EC2/Lambda roles and   │
│ simulation   │  │ snapshot     │  │ least-privilege access │
└──────────────┘  └──────────────┘  └────────────────────────┘
```

### Architecture Rules

- Patients, doctors, receptionists, and administrators use the web or Android client.
- Clients never connect directly to PostgreSQL or S3.
- The FastAPI backend authenticates requests (JWT) and applies role-based authorization (RBAC).
- PostgreSQL 16 stores users and clinic business data.
- S3 stores uploaded and processed files through the backend.
- Lambda processes `uploads/` objects and writes receipt JSON to `processed/` (preventing infinite trigger loops).
- IAM controls permissions for EC2 and Lambda.
- EC2 and EBS are simulated with LocalStack for submission.

---

## Technology Stack

| Area | Package or Technology | Purpose |
| --- | --- | --- |
| Web frontend | HTML5, CSS3, vanilla JavaScript ES modules | Clinic UI and role dashboards |
| API | Python 3.12 (3.10+), FastAPI, Uvicorn | REST API and static frontend serving |
| Database | PostgreSQL 16 in Docker | RDS substitute for local development |
| Cloud emulator | Docker, Docker Compose, LocalStack | EC2, EBS, S3, Lambda, IAM, STS, CloudWatch Logs simulation |
| AWS SDK | boto3, AWS CLI v2 | Cloud resource setup and evidence |
| Authentication | PyJWT, bcrypt | Login tokens and password hashing |
| Database driver | psycopg 3 binary | PostgreSQL access from FastAPI |
| Configuration | python-dotenv, environment variables | Local settings and secrets |
| Android (optional) | Kotlin, Android Studio, Gradle, Retrofit, OkHttp, Gson | Companion mobile client (`com.medidesk.cloud`) |
| Cloud processing | Python 3.11 Lambda | Process S3 uploads and create receipts |

---

## Project Structure

```text
medidesk-localstack-starter/
├── android/                    Kotlin Android Studio project
├── backend/
│   ├── app/                    FastAPI application
│   ├── .venv/                  Local virtual environment (excluded from Git)
│   ├── requirements.txt        Backend Python packages
│   └── smoke_test.py           Complete end-to-end test
├── docs/                       Requirements, architecture, testing, final report template
├── frontend/                   HTML, CSS, and JavaScript
├── init/postgres/              PostgreSQL schema and seed data
├── lambda/process_upload/      Lambda source
├── scripts/
│   ├── setup_localstack.sh     AWS resource setup
│   └── simulate_ec2.py         EC2/EBS/IAM evidence
├── docker-compose.yml          PostgreSQL and LocalStack
├── .env.example                Environment variable template
├── simulation_output.txt       LocalStack resource setup evidence
├── ec2_simulation_output.txt   EC2/EBS/IAM simulation evidence
├── MediDesk-Cloud-debug.apk    Pre-built Android companion APK
└── README.md
```

---

## Prerequisites

Install the following on Windows (Linux/macOS also supported):

1. **Docker Desktop** (using **Hyper-V** or **WSL 2**; must be running with *Engine running*)
2. **Python 3.12** (recommended for `pydantic_core` compatibility) with `py` launcher and `pip`
3. **AWS CLI v2**
4. **Git for Windows** (includes **Git Bash** for `scripts/setup_localstack.sh`)
5. **LocalStack Hobby account** (free `LOCALSTACK_AUTH_TOKEN` from https://app.localstack.cloud/)

*(Optional for building the Android app from source: Android Studio, JDK 17, Android SDK Platform 35.)*

---

## Quick Run & Test Checklist (Windows)

Open PowerShell at your project root (e.g., `C:\Users\<USER>\Downloads\medidesk-localstack-starter`).

### 1. Configure `.env`
```powershell
Copy-Item .env.example .env
notepad .env
```
Replace `LOCALSTACK_AUTH_TOKEN=paste_your_token_here` with your real token from https://app.localstack.cloud/ and save. Never commit or submit `.env`.

### 2. Start Docker Services
```powershell
docker compose up -d
docker compose ps
```
Wait until both `medidesk-postgres` and `medidesk-localstack` show `Up (healthy)`.

Check LocalStack health:
```powershell
curl.exe http://localhost:4566/_localstack/health
```

### 3. Create the Python 3.12 Virtual Environment
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
```

### 4. Initialize LocalStack AWS Resources (Git Bash)
Open **Git Bash** at the project root and run:
```bash
bash scripts/setup_localstack.sh
```
*(If Git Bash reports CRLF line-ending errors, run `sed -i 's/\r$//' scripts/setup_localstack.sh` and re-run.)*

### 5. Start the FastAPI Backend (Keep Terminal Open)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Wait until you see `Uvicorn running on http://0.0.0.0:8000`.

### 6. Run EC2 Simulation & End-to-End Smoke Tests (Second Terminal)
```powershell
cd "$HOME\Downloads\medidesk-localstack-starter"
.\backend\.venv\Scripts\python.exe .\scripts\simulate_ec2.py

cd backend
.\.venv\Scripts\python.exe smoke_test.py
```
Expected result: `ALL END-TO-END TESTS PASSED!` (27/27 checks).

### 7. Verify Services & UI
- **Web App:** http://127.0.0.1:8000
- **Swagger API Docs:** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health
- **PostgreSQL Tables:**
  ```powershell
  docker exec medidesk-postgres psql -U clinic_admin -d medidesk_clinic -c "\dt"
  ```
- **LocalStack S3, Lambda & CloudWatch Check:**
  ```powershell
  $env:AWS_ACCESS_KEY_ID="test"
  $env:AWS_SECRET_ACCESS_KEY="test"
  $env:AWS_DEFAULT_REGION="us-east-1"
  aws --endpoint-url=http://localhost:4566 s3 ls s3://medidesk-clinic-files-local --recursive
  aws --endpoint-url=http://localhost:4566 lambda list-functions
  aws --endpoint-url=http://localhost:4566 logs describe-log-groups
  ```

---

## Linux / macOS Quick Start

```bash
cp .env.example .env
# Set LOCALSTACK_AUTH_TOKEN in .env
docker compose up -d
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
In a second terminal at the project root:
```bash
bash scripts/setup_localstack.sh
backend/.venv/bin/python scripts/simulate_ec2.py
backend/.venv/bin/python backend/smoke_test.py
```

---

## Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@medidesk.local` | `Admin123!` |
| Receptionist | `reception@medidesk.local` | `Reception123!` |
| Doctor | `dr.amina@medidesk.local` | `Doctor123!` |
| Patient | `patient.sara@medidesk.local` | `Patient123!` |

---

## API Routes

| Feature | API Route |
| --- | --- |
| Login, registration, current user | `/api/auth/*` |
| Patient CRUD and patient history | `/api/patients/*` |
| Doctor CRUD and availability | `/api/doctors/*` |
| Appointment CRUD and status changes | `/api/appointments/*` |
| Medical-record CRUD | `/api/records/*` |
| Dashboard summary and live queue | `/api/dashboard/*` |
| S3 upload, download, receipt, and deletion | `/api/files/*` |
| API health and dependencies | `/health` |

---

## Android / Mobile Access

| Device | API URL |
| --- | --- |
| Android Studio emulator | `http://10.0.2.2:8000` |
| Physical phone on PC Mobile Hotspot | `http://<PC-HOTSPOT-IP>:8000` (e.g., `http://192.168.137.1:8000`) |

1. Install `MediDesk-Cloud-debug.apk` on your Android phone (or open `android/` in Android Studio).
2. Connect your phone to your PC's Wi-Fi / Mobile Hotspot and find your PC IPv4 address with `ipconfig`.
3. Allow TCP port `8000` on Private networks in Windows Firewall (Administrator PowerShell):
   ```powershell
   New-NetFirewallRule -DisplayName "MediDesk API TCP 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Domain,Private
   ```
4. Enter `http://<PC-IP>:8000` in the app's **API URL** field on the login screen.

---
Uvicorn is running with --host 0.0.0.0 --port 8000 (not 127.0.0.1).
Windows Firewall allows port 8000 (run once in Administrator PowerShell):
powershell
New-NetFirewallRule -DisplayName "MediDesk API TCP 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Domain,Private
Your Windows network is set to Private (Settings → Network & internet → Wi-Fi / Mobile hotspot → Network profile type → Private).
Case 1: Phone and PC on the same Wi-Fi router
Connect both your PC and phone to the same Wi-Fi network.
On your PC, run ipconfig in PowerShell and find the IPv4 Address under Wireless LAN adapter Wi-Fi (e.g., 192.168.1.25).
On your phone, open http://<WI-FI-IPV4>:8000/health in Chrome (or enter http://<WI-FI-IPV4>:8000 in the Android app's API URL).
(Note: On a public/university Wi-Fi that blocks device-to-device traffic, use Case 2 below instead.)
Case 2: Phone connected to your PC's Mobile Hotspot (Most Reliable)
On your PC, turn on Mobile Hotspot (Settings → Network & internet → Mobile hotspot).
Connect your phone's Wi-Fi to your PC's hotspot.
Run ipconfig in PowerShell and look under Local Area Connection* 9 (or Local Area Connection* 10) — on Windows Mobile Hotspot this is usually 192.168.137.1.
On your phone, open http://192.168.137.1:8000/health in Chrome (or enter http://192.168.137.1:8000 in the Android app's API URL).

## Daily Start / Stop & Database Reset

- **Daily stop:** Press `Ctrl+C` in the Uvicorn terminal, then run `docker compose stop` (or `docker compose down`).
- **Fresh database reset** *(deletes local PostgreSQL & LocalStack data volumes)*:
  ```powershell
  docker compose down -v
  docker compose up -d
  ```
  Then re-run `bash scripts/setup_localstack.sh` in Git Bash.

---

## Troubleshooting

- **Docker reports unhealthy or paused:** Unpause Docker Desktop, check `docker compose logs --tail=100 localstack` (or `postgres`), restart, and re-run `setup_localstack.sh`.
- **`pydantic_core` ImportError on Python 3.15:** Recreate `backend/.venv` using **Python 3.12** (`py -3.12 -m venv .venv`).
- **PowerShell `aws` says `NoCredentials` / `NoRegion`:** Set `$env:AWS_ACCESS_KEY_ID="test"`, `$env:AWS_SECRET_ACCESS_KEY="test"`, and `$env:AWS_DEFAULT_REGION="us-east-1"` in that PowerShell session.
- **Port `5433` busy:** Set `POSTGRES_PORT=5434` in `.env` and run `docker compose up -d --force-recreate postgres`.
- **Port `8000` busy:** Free port `8000` or start Uvicorn on another port.

---

## Team Members

| # | Full Name | Student ID | Contribution |
| --- | --- | --- | --- |
| 1 | Zenbeba Kebenecha | `2792/16` | Backend FastAPI & Auth/RBAC |
| 2 | Babso Batu | `0785/16` | PostgreSQL Schema & Seed Data |
| 3 | Guta Birhanu | `0495/15` | LocalStack S3, Lambda & IAM Setup |
| 4 | Anberber Mengistu | `0712/16` | Frontend HTML/CSS/JS Dashboards |
| 5 | Abebe Shelema | `0522/16` | Testing, Documentation & Demo Video |
| 6 | Nabil Jemal | `2131/16` | Docker & LocalStack Environment Setup, EC2/EBS Simulation & Android Verification |

---


