from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import shutil

from resume_parser import extract_text_from_pdf
from skill_extractor import extract_skills
from similarity_engine import rank_candidates
from job_classifier import train_model, predict_role

app = FastAPI()

# ✅ CORS (for React frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Load dataset once (not every request)
print("Loading dataset...")
dataset = pd.read_csv("data/AI_Resume_Screening.csv")
model, vectorizer = train_model(dataset)
print("Model ready!")

# ✅ Test route
@app.get("/")
def home():
    return {"message": "Backend is running"}

# ✅ Upload + process resume
@app.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    
    # Save uploaded file
    file_path = f"resumes/{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Extract text
    resume_text = extract_text_from_pdf(file_path)

    # Extract skills
    skills = extract_skills(resume_text)

    # Predict role
    predicted_role = predict_role(resume_text, model, vectorizer)

    # Rank candidates
    ranked = rank_candidates(resume_text, dataset)

    top_candidates = ranked[
        ["Name", "Skills", "AI Score (0-100)", "Similarity Score"]
    ].head(5).to_dict(orient="records")

    return {
        "skills": skills,
        "predicted_role": predicted_role,
        "top_candidates": top_candidates
    }