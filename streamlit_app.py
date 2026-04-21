import streamlit as st
import pandas as pd
import requests

st.title("AI Resume Screening System")

st.write("Upload a resume and optionally add a job description.")

# Job Description
jd_text = st.text_area(
    "Enter Job Description (optional)",
    height=150,
    placeholder="Example: Looking for Python, Machine Learning, SQL"
)

# Upload Resume
uploaded_file = st.file_uploader("Upload Resume PDF", type=["pdf"])


# 🔥 API CALL FUNCTION
def call_api(file, jd_text):
    url = "http://127.0.0.1:8000/analyze"

    files = {
        "file": (file.name, file.getvalue(), "application/pdf")
    }

    data = {
        "job_description": jd_text if jd_text else ""
    }

    response = requests.post(url, files=files, data=data)

    return response.json()


# 🔥 MAIN LOGIC
if uploaded_file is not None:

    with st.spinner("Analyzing resume..."):
        result = call_api(uploaded_file, jd_text)

    # Resume Skills
    st.subheader("Detected Resume Skills")
    for skill in result.get("resume_skills", []):
        st.markdown(f"✅ {skill}")

    # JD Skills
    if jd_text:
        st.subheader("JD Skills")
        st.write(result.get("jd_skills", []))

    # Matched Skills
    st.subheader("Matched Skills")
    for skill in result.get("matched_skills", []):
        st.markdown(f"🔥 {skill}")

    # Score
    st.subheader("Match Score")
    st.write(f"{result.get('match_score', 0)} %")

    # AI Analysis
    st.subheader("AI Analysis")
    st.write(result.get("ai_analysis", "N/A"))

    # 🔥 Optional: Candidate Ranking (local CSV)
    try:
        dataset = pd.read_csv("data/AI_Resume_Screening.csv")

        st.subheader("Top Candidates (Dataset Matching)")
        st.dataframe(dataset.head(5))

    except:
        st.warning("Dataset not found or optional feature skipped.")