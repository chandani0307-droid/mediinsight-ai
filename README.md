# MediInsight AI - Hospital Readmission & Operations Analytics

A Data Analytics project, fully SQL (MySQL) based, with AI integration.

## What this project does

Hospitals lose money and patients suffer when a discharged patient returns
within 30 days. MediInsight AI analyses real hospital data, finds which
patients are at high risk of returning, and helps the care team follow up
on Day 2, Day 7 and Day 30.

## Dataset

UCI Diabetes 130-US Hospitals (1999-2008) - real inpatient data:
101,766 encounters, 71,518 patients, 130 hospitals.
Overall 30-day readmission rate: 11.39%.

## AI integration (3 parts)

1. **Readmission risk prediction** - Gradient Boosting model
   (ROC-AUC 0.68) that scores every patient as Low / Medium / High risk,
   with the main risk factors explained.
2. **Automatic insights** - the dashboard generates findings and
   recommended hospital actions from the data.
3. **Text-to-SQL assistant** - staff ask questions in simple English,
   the assistant converts them into SQL. Only SELECT queries are
   allowed, so the data stays safe.

## SQL work

SQL is the main part of this project. The `sql/` folder contains the
MySQL schema and 20 industry-level queries using CTEs, window functions
(ROW_NUMBER, RANK, LAG, running totals), JOINs, CASE segmentation,
subqueries, views and KPI reporting - covering readmission by age,
emergency history, insulin change, A1C testing, discharge destination,
patient risk segmentation and the high-risk follow-up list.
Key finding: patients with 3+ prior emergency visits return at 25.31%,
compared to 10.69% for patients with no emergency history.

## How to run

```
python -m pip install -r requirements.txt
python clean_data.py
python -m streamlit run app.py
```

## Files

- Raw dataset: UCI Diabetes 130-US Hospitals (download from UCI Machine Learning Repository)
- `data/2_dataset_clean.csv` - cleaned dataset
- `clean_data.py` - data cleaning code
- `app.py` - dashboard with AI integration (7 pages)
- `sql/01_create_tables.sql` - MySQL schema (6 tables)
- `sql/02_industry_level_queries.sql` - 20 industry-level SQL queries

Made by Chandani Kumari, Data Science Intern at ElevanceSkills,
under the guidance of Vetri Selvan sir.
