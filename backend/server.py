from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import pdfplumber

app = FastAPI()

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ SKILL DATABASE (you can expand later)
SKILLS_DB = [
    "python", "java", "sql", "machine learning",
    "deep learning", "nlp", "tensorflow", "pytorch",
    "data analysis", "aws", "docker", "react"
]

# ✅ EXTRACT TEXT FROM PDF (FIXED)
def extract_text(file_path):
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
    except:
        text = ""
    return text.lower()


# ✅ EXTRACT SKILLS (FIXED)
def extract_skills(text):
    if not text:
        return []

    found = [skill for skill in SKILLS_DB if skill in text]
    return list(set(found))


# ✅ MATCH LOGIC (FIXED)
def match_skills(resume_skills, jd_skills):
    if not jd_skills:
        return 0

    matched = set(resume_skills) & set(jd_skills)
    score = (len(matched) / len(jd_skills)) * 100
    return score


# ✅ TEST ROUTE
@app.get("/")
def home():
    return {"message": "Backend running 🚀"}


# 🔥 MAIN API
@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    job_description: str = Form(...)
):
    # save file
    contents = await file.read()
    with open("temp.pdf", "wb") as f:
        f.write(contents)

    # extract text
    resume_text = extract_text("temp.pdf")
    jd_text = job_description.lower()

    print("RESUME TEXT:", resume_text[:200])
    print("JD TEXT:", jd_text[:200])

    # extract skills
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    # match
    matched = list(set(resume_skills) & set(jd_skills))
    score = match_skills(resume_skills, jd_skills)

    return {
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "matched_skills": matched,
        "match_score": round(score, 2),
        "ai_analysis": (
            "Strong match" if score > 70 else
            "Moderate match" if score > 40 else
            "Weak match"
        )
    }