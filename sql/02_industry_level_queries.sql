-- ============================================================
-- MediInsight AI - Industry-Level SQL Queries (MySQL 8)
-- SQL is the main part of this project. AI supports it.
-- Techniques used: CTEs, window functions (ROW_NUMBER, RANK,
-- LAG, running totals), JOINs, CASE segmentation, subqueries,
-- views, HAVING, and KPI reporting queries.
-- Note: expired / hospice discharges (disposition 11,13,14,
-- 19,20,21) are excluded from readmission rates, because
-- those patients cannot be readmitted.
-- ============================================================

USE mediinsight;

-- Q1. KPI dashboard query: the headline numbers in one query
SELECT
    COUNT(*) AS total_encounters,
    COUNT(DISTINCT patient_id) AS total_patients,
    ROUND(AVG(time_in_hospital), 1) AS avg_stay_days,
    ROUND(100 * SUM(CASE WHEN readmitted_30d = 1
                          AND discharge_disposition_id NOT IN (11,13,14,19,20,21)
                         THEN 1 ELSE 0 END)
          / SUM(CASE WHEN discharge_disposition_id NOT IN (11,13,14,19,20,21)
                     THEN 1 ELSE 0 END), 2) AS readmission_rate_pct
FROM encounters;

-- Q2. Readmission rate by age group, ranked highest first (window RANK)
WITH age_stats AS (
    SELECT age_group,
           COUNT(*) AS encounters,
           ROUND(100 * AVG(readmitted_30d), 2) AS rate_pct
    FROM encounters
    WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
    GROUP BY age_group
)
SELECT age_group, encounters, rate_pct,
       RANK() OVER (ORDER BY rate_pct DESC) AS risk_rank
FROM age_stats
ORDER BY risk_rank;

-- Q3. Patient risk segmentation using CASE (Low / Medium / High)
SELECT
    CASE
        WHEN number_inpatient + number_emergency >= 3 THEN 'High'
        WHEN number_inpatient + number_emergency >= 1 THEN 'Medium'
        ELSE 'Low'
    END AS risk_segment,
    COUNT(*) AS patients,
    ROUND(100 * AVG(readmitted_30d), 2) AS readmission_rate_pct
FROM encounters
WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY risk_segment
ORDER BY readmission_rate_pct DESC;

-- Q4. Top 10 repeat patients (most encounters) - care-plan candidates
SELECT patient_id,
       COUNT(*) AS total_visits,
       SUM(readmitted_30d) AS times_readmitted_30d,
       ROUND(AVG(time_in_hospital), 1) AS avg_stay_days
FROM encounters
GROUP BY patient_id
ORDER BY total_visits DESC
LIMIT 10;

-- Q5. Each patient's visit sequence with ROW_NUMBER (patient journey)
SELECT patient_id, encounter_id, time_in_hospital, readmitted,
       ROW_NUMBER() OVER (PARTITION BY patient_id
                          ORDER BY encounter_id) AS visit_number
FROM encounters
ORDER BY patient_id, visit_number
LIMIT 50;

-- Q6. Previous visit stay vs current stay using LAG
SELECT patient_id, encounter_id, time_in_hospital,
       LAG(time_in_hospital) OVER (PARTITION BY patient_id
                                   ORDER BY encounter_id) AS previous_stay_days
FROM encounters
ORDER BY patient_id, encounter_id
LIMIT 50;

-- Q7. Running total of readmissions (cumulative KPI trend)
WITH grouped AS (
    SELECT age_group,
           SUM(readmitted_30d) AS readmissions
    FROM encounters
    WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
    GROUP BY age_group
)
SELECT age_group, readmissions,
       SUM(readmissions) OVER (ORDER BY age_group) AS cumulative_readmissions
FROM grouped;

-- Q8. Diagnosis groups ranked by readmission rate (JOIN + window)
WITH diag_stats AS (
    SELECT d.diagnosis_group,
           COUNT(*) AS encounters,
           ROUND(100 * AVG(e.readmitted_30d), 2) AS rate_pct,
           ROUND(AVG(e.time_in_hospital), 2) AS avg_stay_days
    FROM encounters e
    JOIN diagnoses d ON d.encounter_id = e.encounter_id
    WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
    GROUP BY d.diagnosis_group
    HAVING COUNT(*) >= 500
)
SELECT diagnosis_group, encounters, rate_pct, avg_stay_days,
       DENSE_RANK() OVER (ORDER BY rate_pct DESC) AS risk_rank
FROM diag_stats
ORDER BY risk_rank;

-- Q9. Medication burden: more medicines, more risk? (JOIN + CASE bands)
SELECT
    CASE
        WHEN m.num_medications >= 20 THEN '20+ medicines'
        WHEN m.num_medications >= 10 THEN '10-19 medicines'
        ELSE 'Under 10 medicines'
    END AS medicine_band,
    COUNT(*) AS encounters,
    ROUND(100 * AVG(e.readmitted_30d), 2) AS readmission_rate_pct
FROM encounters e
JOIN medications m ON m.encounter_id = e.encounter_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY medicine_band
ORDER BY readmission_rate_pct DESC;

-- Q10. Insulin change analysis (JOIN across encounters + medications)
SELECT m.insulin,
       COUNT(*) AS encounters,
       ROUND(100 * AVG(e.readmitted_30d), 2) AS readmission_rate_pct
FROM encounters e
JOIN medications m ON m.encounter_id = e.encounter_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY m.insulin
ORDER BY readmission_rate_pct DESC;

-- Q11. A1C testing gap: tested vs not tested (JOIN + data quality KPI)
SELECT
    CASE WHEN l.a1c_result IS NULL OR l.a1c_result = 'Unknown'
         THEN 'A1C not recorded' ELSE 'A1C recorded' END AS a1c_status,
    COUNT(*) AS encounters,
    ROUND(100 * AVG(e.readmitted_30d), 2) AS readmission_rate_pct
FROM encounters e
JOIN labs l ON l.encounter_id = e.encounter_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY a1c_status;

-- Q12. Departments (medical specialty) with above-average readmission
--      (subquery in HAVING - a classic industry pattern)
SELECT d.diagnosis_group,
       COUNT(*) AS encounters,
       ROUND(100 * AVG(e.readmitted_30d), 2) AS rate_pct
FROM encounters e
JOIN diagnoses d ON d.encounter_id = e.encounter_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY d.diagnosis_group
HAVING COUNT(*) >= 1000
   AND AVG(e.readmitted_30d) > (
        SELECT AVG(readmitted_30d) FROM encounters
        WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21))
ORDER BY rate_pct DESC;

-- Q13. Emergency history cohort analysis
SELECT
    CASE
        WHEN number_emergency >= 3 THEN '3+ emergency visits'
        WHEN number_emergency >= 1 THEN '1-2 emergency visits'
        ELSE 'No emergency history'
    END AS emergency_cohort,
    COUNT(*) AS encounters,
    ROUND(100 * AVG(readmitted_30d), 2) AS readmission_rate_pct
FROM encounters
WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY emergency_cohort
ORDER BY readmission_rate_pct DESC;

-- Q14. Discharge destination risk (where the patient went after discharge)
SELECT discharge_disposition_id,
       COUNT(*) AS discharges,
       ROUND(100 * AVG(readmitted_30d), 2) AS readmission_rate_pct
FROM encounters
WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY discharge_disposition_id
HAVING COUNT(*) >= 500
ORDER BY readmission_rate_pct DESC;

-- Q15. Length-of-stay bands vs readmission (operations KPI)
SELECT
    CASE
        WHEN time_in_hospital >= 10 THEN '10+ days'
        WHEN time_in_hospital >= 5 THEN '5-9 days'
        WHEN time_in_hospital >= 3 THEN '3-4 days'
        ELSE '1-2 days'
    END AS stay_band,
    COUNT(*) AS encounters,
    ROUND(100 * AVG(readmitted_30d), 2) AS readmission_rate_pct
FROM encounters
WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY stay_band
ORDER BY readmission_rate_pct DESC;

-- Q16. High-risk follow-up list generation (the care team action list)
SELECT e.patient_id, e.encounter_id, e.age_group,
       e.number_inpatient, e.number_emergency,
       m.num_medications, d.diagnosis_group
FROM encounters e
JOIN medications m ON m.encounter_id = e.encounter_id
JOIN diagnoses d ON d.encounter_id = e.encounter_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
  AND (e.number_inpatient + e.number_emergency) >= 2
ORDER BY (e.number_inpatient + e.number_emergency) DESC,
         m.num_medications DESC
LIMIT 100;

-- Q17. Gender and race equity check (responsible analytics)
SELECT p.gender, p.race,
       COUNT(*) AS encounters,
       ROUND(100 * AVG(e.readmitted_30d), 2) AS readmission_rate_pct
FROM encounters e
JOIN patients p ON p.patient_id = e.patient_id
WHERE e.discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY p.gender, p.race
HAVING COUNT(*) >= 1000
ORDER BY readmission_rate_pct DESC;

-- Q18. Share of total readmissions by age group (percentage of whole)
WITH age_stats AS (
    SELECT age_group, SUM(readmitted_30d) AS readmissions
    FROM encounters
    WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
    GROUP BY age_group
)
SELECT age_group, readmissions,
       ROUND(100 * readmissions / SUM(readmissions) OVER (), 2) AS share_pct
FROM age_stats
ORDER BY share_pct DESC;

-- Q19. Create a reusable KPI view for the dashboard (industry practice)
CREATE OR REPLACE VIEW vw_readmission_kpi AS
SELECT age_group,
       COUNT(*) AS encounters,
       ROUND(100 * AVG(readmitted_30d), 2) AS readmission_rate_pct,
       ROUND(AVG(time_in_hospital), 1) AS avg_stay_days
FROM encounters
WHERE discharge_disposition_id NOT IN (11,13,14,19,20,21)
GROUP BY age_group;

SELECT * FROM vw_readmission_kpi ORDER BY readmission_rate_pct DESC;

-- Q20. Data quality audit (missing values report)
SELECT
    COUNT(*) AS total_rows,
    SUM(CASE WHEN age_group IS NULL THEN 1 ELSE 0 END) AS missing_age,
    SUM(CASE WHEN readmitted IS NULL THEN 1 ELSE 0 END) AS missing_outcome,
    COUNT(DISTINCT patient_id) AS distinct_patients,
    COUNT(*) - COUNT(DISTINCT encounter_id) AS duplicate_encounters
FROM encounters;
