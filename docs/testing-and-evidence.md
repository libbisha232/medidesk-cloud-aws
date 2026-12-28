# MediDesk Testing and Submission Evidence

## Automated end-to-end test

Run:

```powershell
cd backend
.\.venv\Scripts\python.exe smoke_test.py
```

The test covers:

- Backend, PostgreSQL, and S3 health
- Login for all four roles
- RBAC denial cases
- Patient CRUD
- Doctor CRUD
- Appointment creation and check-in queue
- Dashboard and queue access
- Medical-record CRUD and patient history
- S3 upload and presigned download
- Lambda receipt processing
- Test-record cleanup

## AWS evidence

Run setup:

```powershell
bash scripts/setup_localstack.sh
```

Run EC2/EBS evidence:

```powershell
.\backend\.venv\Scripts\python.exe .\scripts\simulate_ec2.py
```

Submission evidence files:

- `simulation_output.txt`
- `ec2_simulation_output.txt`

## Recommended screenshots

- `/` login and role dashboards
- PostgreSQL tables
- LocalStack S3 bucket contents
- Lambda function and S3 trigger
- CloudWatch Lambda log group
- IAM roles and policies
- EC2 instance
- EBS volume and snapshot
