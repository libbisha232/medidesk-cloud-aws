# MediDesk Cloud

MediDesk Cloud is a Track A clinic-management project for patient booking,
front-desk queue management, electronic patient records, role-based
administration, file storage, and AWS LocalStack simulation.

The system includes a web interface, a FastAPI backend, PostgreSQL, LocalStack
AWS services, and an optional Kotlin Android client.

## Correct overall architecture

```text
┌──────────────────────────────────────────────────────────┐
│                    MediDesk Client Applications           │
│                                                          │
│  Web Application             Android Kotlin Application  │
│  HTML · CSS · JavaScript     Kotlin · Retrofit · OkHttp  │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTPS / REST API
                             │ JWT bearer authentication
                             ▼
┌──────────────────────────────────────────────────────────┐
│                 MediDesk Backend REST API                 │
│                    Python · FastAPI                       │
│                                                          │
│  Authentication · Role authorization · Business logic     │
│  Patient · Doctor · Appointment · Record · File CRUD      │
└───────────────┬─────────────────────────┬────────────────┘
                │                         │
                │ SQL                     │ S3 API
                ▼                         ▼
┌──────────────────────────┐  ┌─────────────────────────────┐
│       PostgreSQL 16      │  │        LocalStack S3        │
│                          │  │                             │
│ Users                    │  │ uploads/  processed/         │
│ Patients                 │  │ Clinic files and documents   │
│ Doctors                  │  │ Presigned download URLs      │
│ Appointments             │  └──────────────┬──────────────┘
│ Medical records          │                 │ ObjectCreated
│ Uploaded-file metadata   │                 ▼
└──────────────────────────┘  ┌─────────────────────────────┐
                              │          Lambda             │
                              │  Automatic file processing  │
                              │  Receipt JSON creation      │
                              └──────────────┬──────────────┘
                                             │
                                             ▼
                              ┌─────────────────────────────┐
                              │      CloudWatch Logs        │
                              │      Lambda execution logs  │
                              └─────────────────────────────┘

Supporting AWS simulation:
┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐
│ EC2          │  │ EBS          │  │ IAM                  │
│ API host     │  │ Volume and   │  │ EC2/Lambda roles and │
│ simulation   │  │ snapshot     │  │ least-privilege access│
└──────────────┘  └──────────────┘  └──────────────────────┘
```

### Architecture rules

- Patients, doctors, receptionists, and administrators use the web or Android client.
- Clients never connect directly to PostgreSQL or S3.
- The FastAPI backend authenticates requests and applies role-based authorization.
- PostgreSQL stores users and clinic business data.
- S3 stores uploaded and processed files through the backend.
- Lambda processes `uploads/` objects and writes receipt JSON to `processed/`.
- IAM controls permissions for EC2 and Lambda.
- EC2 and EBS are simulated with LocalStack for the project submission.

## Technology stack

| Area | Package or technology | Purpose |
|---|---|---|
| Web frontend | HTML5, CSS3, vanilla JavaScript ES modules | Clinic UI and role dashboards |
| API | Python 3.10+, FastAPI, Uvicorn | REST API and static frontend serving |
| Database | PostgreSQL 16 in Docker | RDS substitute for local development |
| Cloud emulator | Docker, Docker Compose, LocalStack | EC2, EBS, S3, Lambda, IAM, STS, and CloudWatch Logs simulation |
| AWS SDK | boto3, AWS CLI v2 | Cloud resource setup and evidence |
| Authentication | PyJWT, bcrypt | Login tokens and password hashing |
| Database driver | psycopg 3 binary | PostgreSQL access from FastAPI |
| Configuration | python-dotenv, environment variables | Local settings and secrets |
| Android | Kotlin, Android Studio, Gradle, Retrofit, OkHttp, Gson | Optional native mobile client |
| Cloud processing | Python 3.11 Lambda | Process S3 uploads and create receipts |

## Project structure

```text
medidesk-localstack-starter/
├── android/                    Kotlin Android Studio project
├── backend/
│   ├── app/                    FastAPI application
│   ├── .venv/                  Local Windows virtual environment
│   ├── requirements.txt        Backend Python packages
│   └── smoke_test.py           Complete end-to-end test
├── docs/                       Requirements, architecture, testing, report
├── frontend/                   HTML, CSS, and JavaScript
├── init/postgres/              PostgreSQL schema and seed data
├── lambda/process_upload/      Lambda source
├── scripts/
│   ├── setup_localstack.sh     AWS resource setup
│   └── simulate_ec2.py         EC2/EBS/IAM evidence
├── docker-compose.yml          PostgreSQL and LocalStack
├── .env.example                Environment variable template
└── README.md
```

## Required software

### Minimum for the web application

Install the following on Windows, Linux, or macOS:

1. Docker Desktop or Docker Engine with Compose v2
2. Python 3.13 or 
3. pip
4. LocalStack Hobby account and auth token
5. AWS CLI v2
6. Git Bash or WSL on Windows if running `setup_localstack.sh`

Optional:

- Android Studio
- Android SDK Platform 35
- Java/JDK 17
- curl or PowerShell `Invoke-WebRequest`

Docker Desktop must be running before startup. Docker is not optional because
PostgreSQL and LocalStack run as containers.

## Quick start on Windows

The normal project uses **one active API terminal**. Docker runs in detached
containers and can be started from a short PowerShell command, while the
LocalStack setup is a one-time initialization step. An optional terminal can
run smoke tests or EC2 evidence commands.

Project root used in this document:

```text
C:\Users\NABIL\Downloads\medidesk-localstack-starter
```

Open PowerShell or Git Bash at this directory before running the commands
below.

### 1. Copy environment variables

Run from the project root in PowerShell:

```powershell
Copy-Item .env.example .env
```

Open `.env` and set `LOCALSTACK_AUTH_TOKEN` to the token from your LocalStack
account. Never commit or submit `.env`.

The default local database port is `5433` to avoid conflicts with a local
PostgreSQL installation.

```dotenv
AWS_DEFAULT_REGION=us-east-1
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
LOCALSTACK_ENDPOINT=http://localhost:4566
S3_BUCKET_NAME=medidesk-clinic-files-local
LAMBDA_FUNCTION_NAME=medidesk-upload-processor
POSTGRES_DB=medidesk_clinic
POSTGRES_USER=clinic_admin
POSTGRES_PASSWORD=change_me_local_only
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
```

### 2. Start Docker services

**Terminal 1: Docker services**

Run from the project root:

```powershell
docker compose up -d
docker compose ps
```

Wait until `medidesk-postgres` is `healthy`. LocalStack may take longer on its
first startup.

Check LocalStack:

```powershell
curl.exe http://localhost:4566/_localstack/health
docker compose logs --tail=50 localstack
```

### 3. Create the backend virtual environment

Run once from the project root in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
```

On Linux or macOS:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cd ..
```

### 4. Initialize LocalStack AWS resources

This setup normally needs to run once after Docker starts. Run it in Git Bash
from the project root:

```bash
aws --version
bash scripts/setup_localstack.sh
```

The script requires `aws`, `curl`, and `docker`. It creates the S3 bucket,
IAM roles, Lambda function, S3 trigger, and submission output files. On
Windows, it uses `zip` when available and falls back to PowerShell
`Compress-Archive`. It can be rerun safely to update the resources.

For this project, AWS CLI is configured with test credentials from `.env`;
do not add real production credentials to this setup.

### 5. Start the API

**Terminal 2: FastAPI API**

Run from the project root in PowerShell. Use `0.0.0.0` so another device on the
same hotspot or LAN can open MediDesk:

#### Windows (PowerShell)

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Example from the project root:

```powershell
C:\Users\TOFIK\Downloads\medidesk-localstack-starter>
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### Linux or macOS (Terminal)

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Keep this terminal open while using MediDesk.

Open on the Windows PC:

- Web application: `http://127.0.0.1:8000`
- Swagger API: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`

### 6. Open MediDesk from another device

Find the PC IPv4 address from the active hotspot or Wi-Fi adapter:

```powershell
ipconfig
```

For example, if the Wi-Fi adapter shows `IPv4 Address 10.13.86.196`, open:

```text
http://10.13.86.196:8000
```

The phone or other laptop must use the same hotspot/LAN. If Windows is on a
hotspot, set that network profile to **Private** and allow inbound TCP port
8000 in Windows Firewall. Do not use `127.0.0.1` or `localhost` on the other
device.

### Summary: terminals used for normal operation

| Terminal | Directory | Command/purpose | Keep open? |
|---|---|---|---|
| Terminal 1 | Project root | `docker compose up -d` | No; Docker stays running in the background |
| Terminal 2 | `backend/` | Uvicorn API on `0.0.0.0:8000` | Yes, while using MediDesk |
| Git Bash | Project root | `bash scripts/setup_localstack.sh` | Only during setup; rerun when resources need initializing |
| Optional Terminal 3 | Project root or `backend/` | Smoke test, EC2 evidence, or logs | Only while running the command |

Stop the API with `Ctrl+C`. Stop Docker containers with:

```powershell
docker compose down
```

### EC2 and EBS evidence

Run from the project root in PowerShell after Docker and LocalStack are ready:

```powershell
.\backend\.venv\Scripts\python.exe .\scripts\simulate_ec2.py
```

Outputs:

- `simulation_output.txt`
- `ec2_simulation_output.txt`

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@medidesk.local` | `Admin123!` |
| Receptionist | `reception@medidesk.local` | `Reception123!` |
| Doctor | `dr.amina@medidesk.local` | `Doctor123!` |
| Patient | `patient.sara@medidesk.local` | `Patient123!` |

## API and application features

The web and Android clients use the same FastAPI backend:

| Feature | API route |
|---|---|
| Login, registration, current user | `/api/auth/*` |
| Patient CRUD and patient history | `/api/patients/*` |
| Doctor CRUD and availability | `/api/doctors/*` |
| Appointment CRUD and status changes | `/api/appointments/*` |
| Medical-record CRUD | `/api/records/*` |
| Dashboard summary and live queue | `/api/dashboard/*` |
| S3 upload, download, receipt, and deletion | `/api/files/*` |
| API health and dependencies | `/health` |

Main flows:

- Four role-specific dashboards
- Patient and doctor management
- Appointment booking and check-in queue numbers
- Electronic medical records
- Private file upload and presigned download
- Lambda receipt generation
- JWT authentication and role-based authorization

## End-to-end testing

**Optional Terminal 3**

With Docker running and the API available on port `8000`, run the smoke test
from the `backend/` directory:

```powershell
cd backend
.\.venv\Scripts\python.exe smoke_test.py
```

The test verifies login for all roles, RBAC, patient/doctor/appointment/record
CRUD, dashboard and queue access, S3 upload/download, Lambda receipts, and cleanup.

Use the following as submission evidence:

- `simulation_output.txt`
- `ec2_simulation_output.txt`
- Console output from `smoke_test.py`
- Screenshots from the web UI and Swagger
- Screenshots of PostgreSQL, S3, Lambda, IAM, EC2, EBS, and CloudWatch

## Android application

The native Android project is in `android/`.

### Android requirements

- Android Studio
- JDK 17
- Android SDK Platform 35
- Emulator or Android device
- Running MediDesk API

Open the `android` directory in Android Studio, then allow Gradle to sync.
The Android package name is `com.medidesk.cloud`.

### Android API URL

| Device | API URL |
|---|---|
| Android emulator | `http://10.0.2.2:8000` |
| Physical device | `http://<PC-LAN-IP>:8000` |

To find the PC's LAN IP on Windows:

```powershell
ipconfig
```

Use the IPv4 address from the active network adapter. In Windows Firewall,
allow inbound TCP port `8000` for private networks if the physical device is
used. The app includes a configurable API URL field.

When installing the Android app on a physical phone, enter the PC hotspot/LAN
IP in the app's **API URL** field, for example:

```text
http://10.13.86.196:8000
```

## Run on another PC

### Windows

1. Install Docker Desktop, Python 3.10+, AWS CLI v2, Git, and a LocalStack
   Hobby account.
2. Copy the source ZIP or clone the project repository.
3. Do not copy `.env`, private keys, virtual environments, or auth tokens.
4. Copy `.env.example` to `.env`.
5. Set the real LocalStack auth token and unique local credentials.
6. Start Docker:

   ```powershell
   docker compose up -d
   ```

7. Create `backend/.venv` and install `backend/requirements.txt`.
8. Start FastAPI on `0.0.0.0:8000` in a persistent terminal.
9. Run the LocalStack setup script with Git Bash or WSL.
10. Generate EC2 evidence with `scripts/simulate_ec2.py`.
11. Run `backend/smoke_test.py`.

### Linux or macOS

1. Install Docker Engine or Docker Desktop and Docker Compose v2.
2. Install Python 3.10+ and AWS CLI v2.
3. Copy `.env.example` to `.env` and set the LocalStack token.
4. Run:

   ```bash
   docker compose up -d
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

5. In a separate terminal, run `bash scripts/setup_localstack.sh`.

### Fresh database setup

PostgreSQL initialization scripts run only when the database volume is first
created. To intentionally reset local data:

```powershell
docker compose down -v
docker compose up -d
```

This deletes the local PostgreSQL and LocalStack data volumes. Do not use this
command on a machine whose local data must be retained.

## Optional real AWS deployment

The default project is designed for LocalStack and does not require a real AWS
account or billing. Real deployment is optional and requires additional design
and security work.

Before a real deployment:

1. Create separate AWS IAM users and enable MFA.
2. Restrict AWS credentials and secrets using a secret manager or deployment
   environment variables.
3. Create an RDS PostgreSQL database in a private subnet.
4. Restrict database access from the EC2 security group and required Lambda
   security group.
5. Launch an Ubuntu EC2 instance and allow HTTP/HTTPS from approved sources.
6. Allow SSH only from the administrator's IP address.
7. Attach an IAM instance profile with only the required S3 and CloudWatch
   permissions.
8. Attach an EBS volume and create a snapshot for backup evidence.
9. Deploy FastAPI and a reverse proxy such as Nginx.
10. Use HTTPS and a domain or managed certificate.
11. Create private S3 buckets and use presigned URLs.
12. Deploy Lambda with a least-privilege role and S3 trigger.
13. Add CloudWatch log retention, alarms, backup, and cost monitoring.

Do not use the LocalStack `.env` credentials as production credentials.

## Troubleshooting

### Docker reports a service as unhealthy

```powershell
docker compose ps
docker compose logs --tail=100 localstack
docker compose logs --tail=100 postgres
docker compose restart
```

LocalStack resources may need to be recreated after restarting:

```bash
bash scripts/setup_localstack.sh
```

### Port 8000 is unavailable

Find the process using port `8000`:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress, OwningProcess
Get-CimInstance Win32_Process -Filter "ProcessId = <OwningProcess>"
```

Stop the correct process by PID if it is an old API instance:

```powershell
Stop-Process -Id <OwningProcess> -Force
```

Then restart the API with `0.0.0.0:8000`. If a different port is required,
update every Android/API URL reference to use that port.

To allow port `8000` through Windows Firewall on a trusted Private network,
open PowerShell as Administrator:

```powershell
New-NetFirewallRule -DisplayName "MediDesk API TCP 8000" `
  -Direction Inbound -Protocol TCP -LocalPort 8000 `
  -Action Allow -Profile Domain,Private
```

### Port 5433 is unavailable

Set `POSTGRES_PORT` in `.env` to an unused host port, for example `5434`, then
rerun:

```powershell
docker compose up -d --force-recreate postgres
```

Use the same port in `POSTGRES_PORT` for FastAPI.

### PostgreSQL tables are missing

Check container initialization:

```powershell
docker compose logs postgres
docker exec medidesk-postgres psql -U clinic_admin -d medidesk_clinic -c "\dt"
```

If initialization did not run, reset the development volume only when the data
is safe to delete:

```powershell
docker compose down -v
docker compose up -d
```

### Android cannot reach FastAPI

Use a different address for an emulator and a physical device:

| Android device | API URL |
|---|---|
| Android Studio emulator | `http://10.0.2.2:8000` |
| Physical phone on the same Wi-Fi/LAN | `http://<PC-WIFI-IP>:8000` |
| Physical phone connected through the PC hotspot | `http://<PC-HOTSPOT-IP>:8000` |

Do not use `127.0.0.1` or `localhost` as the URL on a physical phone.

#### 1. Start FastAPI on all network interfaces

Run this in the API terminal from `backend/`:

**Windows:**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Confirm it is listening on `0.0.0.0:8000`:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

#### 2. Find the PC address visible to the phone

Run:

```powershell
ipconfig
```

For a phone connected through a Windows PC hotspot, use the IPv4 address of
**Local Area Connection* 10** or the active hotspot/virtual Ethernet adapter.
For an ordinary Wi-Fi connection, use the IPv4 address of **Wi-Fi**.

Example:

```text
http://10.13.86.196:8000
```

The address can change after reconnecting or restarting the hotspot. Always
check `ipconfig` again if the app stops reaching FastAPI.

#### 3. Test the address from the phone

Open this on the phone browser:

```text
http://<PC-LAN-IP>:8000/health
```

A successful response is:

```json
{"status":"ok","postgres":"ok","s3":"ok","bucket":"medidesk-clinic-files-local"}
```

If the browser cannot connect:

- Confirm the phone and PC use the same Wi-Fi or hotspot.
- Set the hotspot/Wi-Fi network to **Private** in Windows.
- Allow TCP port `8000` through Windows Firewall:

  ```powershell
  New-NetFirewallRule -DisplayName "MediDesk API TCP 8000" `
    -Direction Inbound -Protocol TCP -LocalPort 8000 `
    -Action Allow -Profile Domain,Private
  ```

- Check whether the hotspot or router has client isolation enabled.
- Temporarily disable third-party firewall software or VPN software.
- On Android, use the exact value from the health browser test in the app's
  **API URL** field.

If the Android app has cached an old API URL, open **API URL** on the login
screen and replace it with the current address. The app saves this value for
later sessions.

### AWS setup script fails

Check:

- Docker is running
- `.env` contains the LocalStack token
- AWS CLI v2 is installed
- `aws --endpoint-url=http://localhost:4566 sts get-caller-identity` succeeds
- Git Bash or WSL is used on Windows

## Security and submission checklist

- Never submit `.env`
- Never submit LocalStack auth tokens
- Never submit private EC2 key material
- Use `.gitignore` to exclude virtual environments and build outputs
- Keep S3 Block Public Access enabled
- Use JWT tokens and role authorization
- Keep database access behind the FastAPI backend
- Keep Lambda output in a different S3 prefix than upload input
- Add team member contributions to the final report

## Submission evidence

The PDF report requirements are mapped to the following project documents:

- Requirements and use cases: `docs/requirements-and-use-cases.md`
- Architecture and ER model: `docs/architecture-and-data-model.md`
- Testing and evidence: `docs/testing-and-evidence.md`
- Final report sections: `docs/final-report-template.md`
- EC2 and EBS evidence: `ec2_simulation_output.txt`
- LocalStack setup evidence: `simulation_output.txt`
