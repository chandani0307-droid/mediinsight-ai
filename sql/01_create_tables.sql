-- MediInsight AI - MySQL schema
-- One patient can visit the hospital many times, so patients and
-- encounters are separate tables (one-to-many relationship).

CREATE DATABASE IF NOT EXISTS mediinsight;
USE mediinsight;

CREATE TABLE IF NOT EXISTS patients (
    patient_id BIGINT PRIMARY KEY,
    race       VARCHAR(30),
    gender     VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS encounters (
    encounter_id             BIGINT PRIMARY KEY,
    patient_id               BIGINT,
    age_group                VARCHAR(10),
    admission_type_id        INT,
    discharge_disposition_id INT,
    admission_source_id      INT,
    time_in_hospital         INT,
    number_outpatient        INT,
    number_emergency         INT,
    number_inpatient         INT,
    number_diagnoses         INT,
    readmitted               VARCHAR(5),
    readmitted_30d           TINYINT,
    FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
);

CREATE TABLE IF NOT EXISTS diagnoses (
    encounter_id    BIGINT PRIMARY KEY,
    diag_1          VARCHAR(10),
    diag_2          VARCHAR(10),
    diag_3          VARCHAR(10),
    diagnosis_group VARCHAR(30),
    FOREIGN KEY (encounter_id) REFERENCES encounters (encounter_id)
);

CREATE TABLE IF NOT EXISTS medications (
    encounter_id      BIGINT PRIMARY KEY,
    num_medications   INT,
    diabetes_med      VARCHAR(5),
    medication_change VARCHAR(5),
    insulin           VARCHAR(10),
    FOREIGN KEY (encounter_id) REFERENCES encounters (encounter_id)
);

CREATE TABLE IF NOT EXISTS labs (
    encounter_id       BIGINT PRIMARY KEY,
    num_lab_procedures INT,
    num_procedures     INT,
    max_glu_serum      VARCHAR(10),
    a1c_result         VARCHAR(10),
    FOREIGN KEY (encounter_id) REFERENCES encounters (encounter_id)
);

CREATE TABLE IF NOT EXISTS followups (
    followup_id  INT AUTO_INCREMENT PRIMARY KEY,
    encounter_id BIGINT,
    followup_day INT,
    status       VARCHAR(20) DEFAULT 'pending',
    notes        VARCHAR(255),
    FOREIGN KEY (encounter_id) REFERENCES encounters (encounter_id)
);

CREATE INDEX idx_enc_patient ON encounters (patient_id);
CREATE INDEX idx_enc_readmitted ON encounters (readmitted_30d);
CREATE INDEX idx_diag_group ON diagnoses (diagnosis_group);
