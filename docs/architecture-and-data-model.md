# MediDesk Architecture and Data Model

## AWS architecture

```mermaid
flowchart LR
    User[Web or Android client] --> API[FastAPI on EC2 simulation]
    API --> PG[(PostgreSQL Docker replacement for RDS)]
    API --> S3[(Private S3 bucket)]
    S3 -->|ObjectCreated uploads/| Lambda[Lambda receipt processor]
    Lambda --> S3
    Lambda --> Logs[CloudWatch Logs]
    IAM[IAM EC2 and Lambda roles] --> API
    IAM --> Lambda
    EC2[Simulated EC2 instance] --> API
    EBS[Simulated EBS volume and snapshot] --> EC2
```

## Entity relationship model

```mermaid
erDiagram
    USERS ||--o| PATIENTS : represents
    USERS ||--o| DOCTORS : represents
    USERS ||--o{ APPOINTMENTS : creates
    PATIENTS ||--o{ APPOINTMENTS : has
    DOCTORS ||--o{ APPOINTMENTS : receives
    PATIENTS ||--o{ MEDICAL_RECORDS : has
    DOCTORS ||--o{ MEDICAL_RECORDS : writes
    APPOINTMENTS o|--o{ MEDICAL_RECORDS : relates
    PATIENTS ||--o{ UPLOADED_FILES : owns
    MEDICAL_RECORDS o|--o{ UPLOADED_FILES : supports
```

## Security design

- JWT bearer tokens authenticate API requests.
- Role checks enforce patient, receptionist, doctor, and administrator permissions.
- Database access is parameterized through the FastAPI repository routes.
- S3 public access is blocked and downloads use short-lived presigned URLs.
- EC2 and Lambda IAM policies are scoped to the project bucket and required logs.
