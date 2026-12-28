# MediDesk Cloud Final Report

## 1. Introduction and problem statement

MediDesk Cloud provides one role-based system for patient booking, front-desk queue
management, clinical records, and secure document storage.

## 2. Objectives and scope

- Four role-based user experiences
- Patient, doctor, appointment, and medical-record workflows
- Private S3 file storage with Lambda receipts
- LocalStack simulation of EC2, EBS, IAM, S3, and CloudWatch Logs
- PostgreSQL in Docker as the RDS substitute

## 3. Requirements

See `docs/requirements-and-use-cases.md`.

## 4. System design

See `docs/architecture-and-data-model.md`.

## 5. Implementation

Include screenshots of the web UI, role dashboards, API documentation, database,
S3, Lambda, IAM, EC2, EBS, and Android app.

## 6. Testing

Document the automated end-to-end results and each manual browser/Android test.
The automated suite is `backend/smoke_test.py`.

## 7. Security and cost estimate

- JWT authentication
- Role-based authorization
- Private S3 bucket
- Least-privilege IAM policies
- Local-only credentials and no paid AWS resources

## 8. Challenges, conclusion, and future work

Record integration issues, LocalStack limitations, Android emulator networking,
and potential improvements such as HTTPS, real AWS deployment, and stronger audit logs.

## 9. Team contribution

Add each member's name, responsibility, implementation work, testing work, and report sections.
