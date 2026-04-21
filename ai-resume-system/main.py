from fastapi import FastAPI
import pandas as pd

app = FastAPI()

from fastapi import FastAPI
import pandas as pd

app = FastAPI()

df = pd.read_csv("resume.csv")
df["Skills"] = df["Skills"].str.lower()

skill_map = {
    "ml": ["machine learning", "deep learning"],
    "ai": ["machine learning", "deep learning", "nlp"],
    "python": ["python"],
    "nlp": ["nlp", "text processing"],
}

def score_resume(row, required_skills):
    score = 0
    skills_text = row["Skills"]
    
    for skill in required_skills:
        if skill in skills_text:
            score += 1
        elif skill in skill_map:
            for related in skill_map[skill]:
                if related in skills_text:
                    score += 0.8
    
    score += row["Experience (Years)"] * 0.5
    score += row["Projects Count"] * 0.3
    
    return score

@app.get("/")
def home():
    return {"message": "AI Resume Screener Running 🚀"}

@app.get("/rank")
def rank_candidates(skills: str):
    required_skills = [s.strip().lower() for s in skills.split(",")]
    
    df["Match Score"] = df.apply(lambda row: score_resume(row, required_skills), axis=1)
    
    top = df.sort_values(by="Match Score", ascending=False).head(5)
    
    return top[["Name", "Skills", "Experience (Years)", "Match Score"]].to_dict()