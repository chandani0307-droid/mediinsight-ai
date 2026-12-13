# MediInsight AI - dataset cleaning
# Cleans the raw dataset and creates 2_dataset_clean.csv
# Run: python clean_data.py

import pandas as pd

# 1) Load raw data
df = pd.read_csv("data/1_dataset_raw.csv")
print("Raw data:", df.shape)

# 2) "?" means missing, convert it to empty (NaN)
df = df.replace("?", pd.NA)

# 3) Keep only the useful columns (for the demo)
cols = [
    "encounter_id", "patient_nbr", "race", "gender", "age",
    "admission_type_id", "discharge_disposition_id", "admission_source_id",
    "time_in_hospital", "medical_specialty", "num_lab_procedures",
    "num_procedures", "num_medications", "number_outpatient",
    "number_emergency", "number_inpatient", "diag_1",
    "number_diagnoses", "max_glu_serum", "A1Cresult", "insulin",
    "change", "diabetesMed", "readmitted",
]
df = df[cols]

# 4) Convert age "[70-80)" to the number 75 (middle value)
df["age_num"] = df["age"].str.extract(r"\[(\d+)-")[0].astype(int) + 5

# 5) Target column: 1 if readmitted within 30 days, else 0
df["readmitted_30d"] = (df["readmitted"] == "<30").astype(int)

# 6) Patients who expired / went to hospice cannot be readmitted
#    Flag them so they stay out of the analysis
expired_codes = [11, 13, 14, 19, 20, 21]
df["eligible"] = (~df["discharge_disposition_id"].isin(expired_codes)).astype(int)

# 7) Fill missing text values with "Unknown"
for col in ["race", "medical_specialty", "diag_1", "max_glu_serum", "A1Cresult"]:
    df[col] = df[col].fillna("Unknown")

# 8) Remove duplicate encounters
df = df.drop_duplicates(subset="encounter_id")

# 9) Save the clean data
df.to_csv("data/2_dataset_clean.csv", index=False)
print("Clean data saved:", df.shape)

# 10) Quick check - the correct readmission rate
ok = df[df["eligible"] == 1]
rate = ok["readmitted_30d"].mean() * 100
print("Total encounters:", len(df))
print("Total patients:", df["patient_nbr"].nunique())
print("30-day readmission rate: %.2f%%" % rate)
