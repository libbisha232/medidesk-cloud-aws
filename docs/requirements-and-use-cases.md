# MediDesk Requirements and Use Cases

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Users authenticate with email and password and receive a JWT session. |
| FR-02 | Receptionists and administrators can register and maintain patients. |
| FR-03 | Patients can view and cancel their own appointments. |
| FR-04 | Staff can create, update, and change appointment status. |
| FR-05 | Doctors can create and update medical records. |
| FR-06 | Administrators can maintain doctor profiles. |
| FR-07 | Receptionists can view and manage the live check-in queue. |
| FR-08 | Authorized users can upload clinic files to private S3 storage. |
| FR-09 | Users receive temporary presigned URLs for authorized downloads. |
| FR-10 | S3 upload events trigger Lambda processing and create JSON receipts. |

## Non-functional requirements

- RBAC must prevent one role from performing another role's restricted operations.
- The database must remain behind the API; clients must never connect directly.
- Sensitive credentials must be environment variables and excluded from source submission.
- The S3 bucket must remain private.
- API and database setup must be repeatable through scripts and Docker.
- Core CRUD operations must return consistent HTTP status codes.
- The system must work locally with LocalStack and PostgreSQL.

## Use cases

```mermaid
flowchart LR
    Patient[Patient] --> Login[Login]
    Patient --> Book[Book appointment]
    Patient --> History[View records and files]
    Receptionist[Receptionist] --> Login
    Receptionist --> Register[Register patients]
    Receptionist --> Queue[Manage check-in queue]
    Doctor[Doctor] --> Login
    Doctor --> Schedule[View schedule]
    Doctor --> Record[Create medical record]
    Admin[Administrator] --> Login
    Admin --> Staff[Manage doctors]
    Admin --> Report[View dashboard]
```
