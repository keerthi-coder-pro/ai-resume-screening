import spacy

nlp = spacy.load("en_core_web_sm")

skills_db = [
    "python",
    "machine learning",
    "data science",
    "sql",
    "deep learning",
    "java",
    "c++",
    "tensorflow",
    "pandas",
    "numpy"
]

def extract_skills(text):
    doc = nlp(text.lower())

    found_skills = []

    for skill in skills_db:
        if skill in text.lower():
            found_skills.append(skill)

    return found_skills