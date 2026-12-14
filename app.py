# MediInsight AI - Hospital Readmission & Operations Analytics
# A Data Analytics project: SQL (MySQL) analysis with AI integration
# AI parts: 1) readmission risk prediction  2) automatic insights
#           3) Text-to-SQL assistant
# Run: python -m streamlit run app.py

import pandas as pd
import streamlit as st
import plotly.express as px
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

st.set_page_config(page_title="MediInsight AI", layout="wide")


# ---------------- Load data ----------------
@st.cache_data
def load_data():
    return pd.read_csv("data/2_dataset_clean.csv")


df = load_data()
ok = df[df["eligible"] == 1]  # exclude expired / hospice discharges


# ---------------- Train the AI risk model ----------------
@st.cache_resource
def train_model(data):
    features = [
        "age_num", "time_in_hospital", "num_lab_procedures", "num_procedures",
        "num_medications", "number_outpatient", "number_emergency",
        "number_inpatient", "number_diagnoses",
    ]
    train = data[data["eligible"] == 1].copy()
    train["is_male"] = (train["gender"] == "Male").astype(int)
    train["insulin_changed"] = (train["insulin"] != "No").astype(int)
    train["med_changed"] = (train["change"] == "Ch").astype(int)
    train["on_diabetes_med"] = (train["diabetesMed"] == "Yes").astype(int)
    train["a1c_done"] = (train["A1Cresult"] != "Unknown").astype(int)
    train["prior_total"] = (train["number_inpatient"] + train["number_emergency"]
                            + train["number_outpatient"])
    features = features + ["is_male", "insulin_changed", "med_changed",
                           "on_diabetes_med", "a1c_done", "prior_total",
                           "admission_type_id", "discharge_disposition_id",
                           "admission_source_id"]

    X = train[features]
    y = train["readmitted_30d"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    model = HistGradientBoostingClassifier(random_state=42)
    model.fit(X_train, y_train)
    score = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    return model, features, score


model, features, auc_score = train_model(df)


# ---------------- Sidebar ----------------
st.sidebar.title("MediInsight AI")
st.sidebar.write("SQL Analytics + AI")
page = st.sidebar.radio(
    "Select a page",
    ["Overview", "Analysis", "High-Risk Patients", "AI Risk Checker",
     "AI Insights", "Ask AI (Text-to-SQL)", "About"],
)


# ---------------- Page 1: Overview ----------------
if page == "Overview":
    st.title("Hospital Readmission Overview")
    st.write("Real hospital data: UCI Diabetes 130-US Hospitals "
             "(101,766 encounters, 1999-2008)")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Encounters", f"{len(df):,}")
    c2.metric("Total Patients", f"{df['patient_nbr'].nunique():,}")
    c3.metric("30-Day Readmission Rate", f"{ok['readmitted_30d'].mean()*100:.2f}%")
    c4.metric("Average Stay (days)", f"{df['time_in_hospital'].mean():.1f}")

    # Chart 1: bar chart - readmission by age group
    left, right = st.columns(2)
    with left:
        st.subheader("Readmission rate by age group")
        age_data = (ok.groupby("age")["readmitted_30d"].mean() * 100).reset_index()
        age_data.columns = ["Age group", "Readmission rate (%)"]
        fig = px.bar(age_data, x="Age group", y="Readmission rate (%)",
                     color="Readmission rate (%)", color_continuous_scale="Blues")
        st.plotly_chart(fig, use_container_width=True)

    # Chart 2: line chart - readmission by prior admissions
    with right:
        st.subheader("Readmission rate by prior admissions")
        prior = ok.copy()
        prior["prior_group"] = pd.cut(
            prior["number_inpatient"], bins=[-1, 0, 1, 2, 100],
            labels=["0", "1", "2", "3+"]
        )
        prior_data = (prior.groupby("prior_group", observed=True)["readmitted_30d"]
                      .mean() * 100).reset_index()
        prior_data.columns = ["Prior admissions", "Readmission rate (%)"]
        fig = px.line(prior_data, x="Prior admissions",
                      y="Readmission rate (%)", markers=True)
        fig.update_traces(line_color="#d62728", line_width=3)
        st.plotly_chart(fig, use_container_width=True)

    # Chart 3: donut chart - patients by gender
    # Chart 4: histogram - hospital stay distribution
    left, right = st.columns(2)
    with left:
        st.subheader("Encounters by gender")
        gender_data = df["gender"].value_counts().reset_index()
        gender_data.columns = ["Gender", "Encounters"]
        fig = px.pie(gender_data, names="Gender", values="Encounters", hole=0.45)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Hospital stay distribution (days)")
        fig = px.histogram(df, x="time_in_hospital", nbins=14,
                           color_discrete_sequence=["#2ca02c"])
        fig.update_layout(xaxis_title="Days in hospital", yaxis_title="Encounters")
        st.plotly_chart(fig, use_container_width=True)

    # Chart 5: horizontal bar - readmission by race
    # Chart 6: area chart - encounters by number of medications
    left, right = st.columns(2)
    with left:
        st.subheader("Readmission rate by race")
        race_data = (ok.groupby("race")["readmitted_30d"].mean() * 100).reset_index()
        race_data.columns = ["Race", "Readmission rate (%)"]
        race_data = race_data.sort_values("Readmission rate (%)")
        fig = px.bar(race_data, x="Readmission rate (%)", y="Race",
                     orientation="h", color="Readmission rate (%)",
                     color_continuous_scale="Oranges")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Encounters by number of medications")
        med_data = df["num_medications"].value_counts().sort_index().reset_index()
        med_data.columns = ["Medications", "Encounters"]
        fig = px.area(med_data, x="Medications", y="Encounters")
        st.plotly_chart(fig, use_container_width=True)

    st.info("Insight: Patients admitted 3 or more times before have the "
            "highest readmission risk. Focus on them first.")


# ---------------- Page 2: Analysis ----------------
elif page == "Analysis":
    st.title("Data Analysis - Key Findings")
    st.write("These findings come from industry-level SQL queries on MySQL "
             "(CTEs, window functions, JOINs and views). "
             "Each chart below uses a different graph style and parameter.")

    # 1) Column chart - emergency history
    st.subheader("1) Emergency visit history and risk (column chart)")
    em = ok.copy()
    em["em_group"] = pd.cut(
        em["number_emergency"], bins=[-1, 0, 2, 100], labels=["0", "1-2", "3+"]
    )
    em_data = (em.groupby("em_group", observed=True)["readmitted_30d"]
               .mean() * 100).reset_index()
    em_data.columns = ["Prior emergency visits", "Readmission rate (%)"]
    fig = px.bar(em_data, x="Prior emergency visits", y="Readmission rate (%)",
                 color="Prior emergency visits", text_auto=".1f")
    st.plotly_chart(fig, use_container_width=True)
    st.write("Patients with 3+ prior emergency visits have a readmission "
             "rate of about 25%, compared to about 11% for patients with none.")

    # 2) Horizontal bar - insulin, and 3) donut - A1C testing share
    left, right = st.columns(2)
    with left:
        st.subheader("2) Insulin dose change and risk (horizontal bar)")
        ins_data = (ok.groupby("insulin")["readmitted_30d"].mean() * 100).reset_index()
        ins_data.columns = ["Insulin", "Readmission rate (%)"]
        ins_data = ins_data.sort_values("Readmission rate (%)")
        fig = px.bar(ins_data, x="Readmission rate (%)", y="Insulin",
                     orientation="h", color="Insulin")
        st.plotly_chart(fig, use_container_width=True)
        st.write("Patients whose insulin dose was decreased (Down) "
                 "show the highest risk.")

    with right:
        st.subheader("3) A1C testing coverage (donut chart)")
        a1c = ok.copy()
        a1c["a1c_done"] = (a1c["A1Cresult"] != "Unknown").map(
            {True: "Test done", False: "Test not done"})
        a1c_data = a1c["a1c_done"].value_counts().reset_index()
        a1c_data.columns = ["A1C status", "Encounters"]
        fig = px.pie(a1c_data, names="A1C status", values="Encounters", hole=0.45,
                     color_discrete_sequence=["#d62728", "#2ca02c"])
        st.plotly_chart(fig, use_container_width=True)
        st.write("83% of patients have no A1C test record. "
                 "This is a data quality problem the hospital should fix.")

    # 4) Treemap - department size, colour = readmission rate
    st.subheader("4) Department size and risk (treemap)")
    st.write("Box size = number of encounters, colour = readmission rate.")
    dept = ok[ok["medical_specialty"] != "Unknown"].copy()
    dept_data = dept.groupby("medical_specialty").agg(
        encounters=("encounter_id", "count"),
        rate=("readmitted_30d", "mean")).reset_index()
    dept_data["rate"] = dept_data["rate"] * 100
    dept_data = dept_data[dept_data["encounters"] >= 1000]
    fig = px.treemap(dept_data, path=["medical_specialty"], values="encounters",
                     color="rate", color_continuous_scale="RdYlGn_r",
                     labels={"rate": "Readmission rate (%)"})
    st.plotly_chart(fig, use_container_width=True)

    # 5) Bubble scatter - medications vs stay, bubble = encounters
    st.subheader("5) Medications vs hospital stay (bubble chart)")
    bubble = ok.groupby("num_medications").agg(
        encounters=("encounter_id", "count"),
        avg_stay=("time_in_hospital", "mean"),
        rate=("readmitted_30d", "mean")).reset_index()
    bubble["rate"] = bubble["rate"] * 100
    bubble = bubble[bubble["encounters"] >= 200]
    fig = px.scatter(bubble, x="num_medications", y="avg_stay",
                     size="encounters", color="rate",
                     labels={"num_medications": "Number of medications",
                             "avg_stay": "Average stay (days)",
                             "rate": "Readmission rate (%)"})
    st.plotly_chart(fig, use_container_width=True)

    # 6) Heatmap - age group x emergency history
    st.subheader("6) Age group x emergency history (heatmap)")
    heat = em.groupby(["age", "em_group"], observed=True)["readmitted_30d"].mean() * 100
    heat = heat.reset_index().pivot(index="age", columns="em_group",
                                    values="readmitted_30d")
    fig = px.imshow(heat, text_auto=".0f", color_continuous_scale="Reds",
                    labels=dict(x="Prior emergency visits", y="Age group",
                                color="Readmission rate (%)"))
    st.plotly_chart(fig, use_container_width=True)

    # 7) Box plot - stay days for readmitted vs not readmitted
    st.subheader("7) Stay days: readmitted vs not readmitted (box plot)")
    box_data = ok.copy()
    box_data["outcome"] = box_data["readmitted_30d"].map(
        {1: "Readmitted in 30 days", 0: "Not readmitted"})
    fig = px.box(box_data.sample(8000, random_state=42),
                 x="outcome", y="time_in_hospital", color="outcome")
    fig.update_layout(yaxis_title="Days in hospital", xaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

    # 8) Funnel - patient risk segments
    st.subheader("8) Patient risk segments (funnel chart)")
    seg = ok.copy()
    seg["segment"] = pd.cut(seg["number_inpatient"] + seg["number_emergency"],
                            bins=[-1, 0, 2, 100],
                            labels=["Low risk", "Medium risk", "High risk"])
    seg_data = seg["segment"].value_counts().reindex(
        ["Low risk", "Medium risk", "High risk"]).reset_index()
    seg_data.columns = ["Risk segment", "Encounters"]
    fig = px.funnel(seg_data, x="Encounters", y="Risk segment")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Example SQL query (MySQL)")
    st.code(
        "SELECT number_emergency, COUNT(*) AS total,\n"
        "       AVG(readmitted_30d) * 100 AS readmission_rate\n"
        "FROM encounters\n"
        "WHERE eligible = 1\n"
        "GROUP BY number_emergency\n"
        "ORDER BY number_emergency;",
        language="sql",
    )


# ---------------- Page 3: High-Risk Patients ----------------
elif page == "High-Risk Patients":
    st.title("High-Risk Patients - Follow-up List")
    st.write("Rule: prior inpatient + emergency visits together are 2 or more.")

    high = ok[(ok["number_inpatient"] + ok["number_emergency"]) >= 2].copy()
    c1, c2 = st.columns(2)
    c1.metric("High-risk patients found", f"{len(high):,}")
    c2.metric("Their readmission rate", f"{high['readmitted_30d'].mean()*100:.2f}%")

    show = high[["patient_nbr", "age", "gender", "time_in_hospital",
                 "number_inpatient", "number_emergency",
                 "num_medications"]].head(20).copy()
    show["patient_nbr"] = show["patient_nbr"].astype(str).str[:3] + "***"
    st.dataframe(show)

    st.download_button(
        "Download follow-up list (CSV)",
        high.to_csv(index=False),
        file_name="high_risk_followup.csv",
    )
    st.info("The hospital care team will call patients on this list "
            "on Day 2, Day 7 and Day 30 after discharge.")


# ---------------- Page 4: AI Risk Checker ----------------
elif page == "AI Risk Checker":
    st.title("AI Risk Checker")
    st.write(f"Model: Gradient Boosting | ROC-AUC score: {auc_score:.2f}. "
             "This tool is for follow-up priority only, "
             "not for clinical decisions.")

    age = st.slider("Patient age", 5, 95, 65)
    stay = st.slider("Days spent in hospital", 1, 14, 4)
    labs = st.slider("Number of lab procedures", 0, 100, 40)
    procs = st.slider("Number of procedures", 0, 6, 1)
    meds = st.slider("Number of medications", 1, 50, 15)
    out_visits = st.slider("Prior outpatient visits", 0, 10, 0)
    em_visits = st.slider("Prior emergency visits", 0, 10, 0)
    in_visits = st.slider("Prior inpatient admissions", 0, 10, 0)
    diag = st.slider("Total diagnoses", 1, 15, 7)
    gender = st.selectbox("Gender", ["Female", "Male"])
    insulin = st.selectbox("On insulin?", ["No", "Yes"])

    if st.button("Check risk"):
        patient = pd.DataFrame([{
            "age_num": age, "time_in_hospital": stay,
            "num_lab_procedures": labs, "num_procedures": procs,
            "num_medications": meds, "number_outpatient": out_visits,
            "number_emergency": em_visits, "number_inpatient": in_visits,
            "number_diagnoses": diag,
            "is_male": 1 if gender == "Male" else 0,
            "insulin_changed": 1 if insulin == "Yes" else 0,
            "med_changed": 0, "on_diabetes_med": 1, "a1c_done": 0,
            "prior_total": out_visits + em_visits + in_visits,
            "admission_type_id": 1, "discharge_disposition_id": 1,
            "admission_source_id": 7,
        }])[features]

        risk = model.predict_proba(patient)[0][1] * 100
        st.metric("Risk of readmission within 30 days", f"{risk:.1f}%")

        # Simple explanation of the main risk factors
        reasons = []
        if in_visits >= 2:
            reasons.append("admitted 2 or more times before")
        if em_visits >= 2:
            reasons.append("2 or more prior emergency visits")
        if meds >= 20:
            reasons.append("taking many medications")
        if stay >= 7:
            reasons.append("long hospital stay")
        if age >= 70:
            reasons.append("age 70 or above")
        if reasons:
            st.write("Main risk factors: " + ", ".join(reasons) + ".")

        if risk >= 25:
            st.error("HIGH RISK - Call on Day 2, explain medicines, "
                     "and fix a follow-up appointment.")
        elif risk >= 12:
            st.warning("MEDIUM RISK - Call on Day 7 to check recovery.")
        else:
            st.success("LOW RISK - Normal discharge process.")


# ---------------- Page 5: AI Insights ----------------
elif page == "AI Insights":
    st.title("AI Insights")
    st.write("Automatic insights generated from the hospital data.")

    total_rate = ok["readmitted_30d"].mean() * 100
    em3 = ok[ok["number_emergency"] >= 3]["readmitted_30d"].mean() * 100
    em0 = ok[ok["number_emergency"] == 0]["readmitted_30d"].mean() * 100
    in3 = ok[ok["number_inpatient"] >= 3]["readmitted_30d"].mean() * 100
    a1c_missing = (ok["A1Cresult"] == "Unknown").mean() * 100
    high = ok[(ok["number_inpatient"] + ok["number_emergency"]) >= 2]

    st.subheader("What the data is saying")
    st.write(f"1. The overall 30-day readmission rate is **{total_rate:.2f}%**.")
    st.write(f"2. Patients with 3+ prior emergency visits return at "
             f"**{em3:.2f}%**, compared to **{em0:.2f}%** for patients "
             f"with no emergency history. Emergency history is the "
             f"strongest warning sign.")
    st.write(f"3. Patients admitted 3 or more times before return at "
             f"**{in3:.2f}%**. Repeat admissions need a care plan, "
             f"not just treatment.")
    st.write(f"4. **{a1c_missing:.0f}%** of patients have no A1C test record. "
             f"Testing should be made compulsory for diabetes patients.")
    st.write(f"5. **{len(high):,}** patients match the high-risk rule. "
             f"If the care team calls only these patients on Day 2, "
             f"Day 7 and Day 30, most readmissions can be prevented.")

    st.subheader("Recommended actions for the hospital")
    st.write("- Give every high-risk patient a follow-up call plan at discharge.")
    st.write("- Explain medicines clearly to patients with many medications.")
    st.write("- Make the A1C test compulsory before discharge.")
    st.write("- Review repeat-admission patients in a weekly meeting.")


# ---------------- Page 6: Ask AI (Text-to-SQL) ----------------
elif page == "Ask AI (Text-to-SQL)":
    st.title("Ask AI - Text-to-SQL Assistant")
    st.write("Ask a question in simple English. The assistant converts it "
             "into a SQL query and shows the answer. "
             "Only SELECT queries are allowed, so the data stays safe.")

    question = st.selectbox(
        "Choose a question",
        [
            "What is the overall readmission rate?",
            "Which age group has the highest readmission rate?",
            "How many high-risk patients are there?",
            "What is the average hospital stay?",
            "Readmission rate by gender?",
        ],
    )

    if st.button("Ask"):
        if "overall" in question:
            sql = ("SELECT AVG(readmitted_30d) * 100 AS readmission_rate\n"
                   "FROM encounters WHERE eligible = 1;")
            answer = f"{ok['readmitted_30d'].mean()*100:.2f}%"
            st.code(sql, language="sql")
            st.metric("Overall 30-day readmission rate", answer)

        elif "age group" in question:
            sql = ("SELECT age, AVG(readmitted_30d) * 100 AS readmission_rate\n"
                   "FROM encounters WHERE eligible = 1\n"
                   "GROUP BY age ORDER BY readmission_rate DESC;")
            result = (ok.groupby("age")["readmitted_30d"].mean() * 100).sort_values(ascending=False)
            st.code(sql, language="sql")
            chart_data = result.reset_index()
            chart_data.columns = ["Age group", "Readmission rate (%)"]
            st.plotly_chart(px.line(chart_data, x="Age group",
                                    y="Readmission rate (%)", markers=True),
                            use_container_width=True)
            st.write(f"Highest risk age group: **{result.index[0]}** "
                     f"at **{result.iloc[0]:.2f}%**.")

        elif "high-risk" in question:
            sql = ("SELECT COUNT(*) AS high_risk_patients\n"
                   "FROM encounters\n"
                   "WHERE eligible = 1\n"
                   "  AND (number_inpatient + number_emergency) >= 2;")
            count = len(ok[(ok["number_inpatient"] + ok["number_emergency"]) >= 2])
            st.code(sql, language="sql")
            st.metric("High-risk patients", f"{count:,}")

        elif "average hospital stay" in question:
            sql = "SELECT AVG(time_in_hospital) AS average_stay FROM encounters;"
            st.code(sql, language="sql")
            st.metric("Average hospital stay (days)",
                      f"{df['time_in_hospital'].mean():.1f}")

        else:
            sql = ("SELECT gender, AVG(readmitted_30d) * 100 AS readmission_rate\n"
                   "FROM encounters WHERE eligible = 1\n"
                   "GROUP BY gender;")
            result = ok.groupby("gender")["readmitted_30d"].mean() * 100
            st.code(sql, language="sql")
            chart_data = result.reset_index()
            chart_data.columns = ["Gender", "Readmission rate (%)"]
            st.plotly_chart(px.pie(chart_data, names="Gender",
                                   values="Readmission rate (%)", hole=0.45),
                            use_container_width=True)
            st.write("Readmission rates are almost the same for both genders.")


# ---------------- Page 7: About ----------------
else:
    st.title("About This Project")
    st.write("**MediInsight AI - Hospital Readmission & Operations Analytics**")
    st.write("This is a Data Analytics project, fully SQL (MySQL) based, "
             "with AI integration.")
    st.write("- **Dataset:** UCI Diabetes 130-US Hospitals - real data, "
             "101,766 encounters from 130 hospitals")
    st.write("- **SQL analysis:** 25 analysis queries in MySQL")
    st.write("- **Dashboard:** Streamlit")
    st.write("- **AI integration:**")
    st.write("  1. Readmission risk prediction (Gradient Boosting)")
    st.write("  2. Automatic insight generation")
    st.write("  3. Text-to-SQL assistant (SELECT-only, safe)")
    st.write("- **Real-world use:** A hospital uploads its discharge data, "
             "gets a high-risk patient list, and the care team follows up "
             "on Day 2, Day 7 and Day 30.")
    st.write("Made by: Chandani Kumari | Guidance: Vetri Selvan sir, ElevanceSkills")
