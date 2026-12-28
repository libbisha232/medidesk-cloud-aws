-- MediDesk Cloud: Development Seed Data (PostgreSQL 16)
-- Idempotent: safe to run repeatedly on an initialized database.
-- All dev passwords are bcrypt-hashed via pgcrypto (NOT for production use).

-- ---------------------------------------------------------------------------
-- 1. Users (admin, receptionist, 2 doctors, 3 patients)
--    Dev credentials:
--      admin@medidesk.local        / Admin123!
--      reception@medidesk.local    / Reception123!
--      dr.amina@medidesk.local     / Doctor123!
--      dr.daniel@medidesk.local    / Doctor123!
--      patient.sara@medidesk.local / Patient123!
--      patient.omar@medidesk.local / Patient123!
--      patient.liam@medidesk.local / Patient123!
-- ---------------------------------------------------------------------------
INSERT INTO users (id, full_name, email, password_hash, role, phone, is_active) VALUES
    ('11111111-1111-1111-1111-111111111101', 'Maya Hassan',     'admin@medidesk.local',        crypt('Admin123!',     gen_salt('bf')), 'admin',        '+251-911-000101', TRUE),
    ('11111111-1111-1111-1111-111111111102', 'Hanna Bekele',    'reception@medidesk.local',    crypt('Reception123!', gen_salt('bf')), 'receptionist', '+251-911-000102', TRUE),
    ('11111111-1111-1111-1111-111111111103', 'Dr. Amina Yusuf', 'dr.amina@medidesk.local',     crypt('Doctor123!',    gen_salt('bf')), 'doctor',       '+251-911-000201', TRUE),
    ('11111111-1111-1111-1111-111111111104', 'Dr. Daniel K.',   'dr.daniel@medidesk.local',    crypt('Doctor123!',    gen_salt('bf')), 'doctor',       '+251-911-000202', TRUE),
    ('11111111-1111-1111-1111-111111111105', 'Sara Tadesse',    'patient.sara@medidesk.local', crypt('Patient123!',   gen_salt('bf')), 'patient',      '+251-911-000301', TRUE),
    ('11111111-1111-1111-1111-111111111106', 'Omar Ibrahim',    'patient.omar@medidesk.local', crypt('Patient123!',   gen_salt('bf')), 'patient',      '+251-911-000302', TRUE),
    ('11111111-1111-1111-1111-111111111107', 'Liam Tesfaye',    'patient.liam@medidesk.local', crypt('Patient123!',   gen_salt('bf')), 'patient',      '+251-911-000303', TRUE)
ON CONFLICT (email) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 2. Doctors
-- ---------------------------------------------------------------------------
INSERT INTO doctors (id, user_id, specialty, license_number, room_number, is_available) VALUES
    ('22222222-2222-2222-2222-222222222201', '11111111-1111-1111-1111-111111111103', 'General Medicine', 'LIC-MD-1001', 'Room 101', TRUE),
    ('22222222-2222-2222-2222-222222222202', '11111111-1111-1111-1111-111111111104', 'Cardiology',       'LIC-MD-1002', 'Room 204', TRUE)
ON CONFLICT (user_id) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 3. Patients
-- ---------------------------------------------------------------------------
INSERT INTO patients (id, user_id, patient_code, date_of_birth, sex, blood_type, allergies, emergency_contact) VALUES
    ('33333333-3333-3333-3333-333333333301', '11111111-1111-1111-1111-111111111105', 'PAT-1001', '1994-05-12', 'Female', 'O+', 'Penicillin', 'Dawit Tadesse (+251-911-900301)'),
    ('33333333-3333-3333-3333-333333333302', '11111111-1111-1111-1111-111111111106', 'PAT-1002', '1988-11-23', 'Male',   'A+', 'None',       'Salma Ibrahim (+251-911-900302)'),
    ('33333333-3333-3333-3333-333333333303', '11111111-1111-1111-1111-111111111107', 'PAT-1003', '2001-02-09', 'Male',   'B-', 'Peanuts',    'Selam Tesfaye (+251-911-900303)')
ON CONFLICT (patient_code) DO NOTHING;
