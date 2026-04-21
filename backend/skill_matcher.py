def match_skills(resume_skills, job_description):
    
    job_description = job_description.lower()
    
    matched = 0

    for skill in resume_skills:
        if skill in job_description:
            matched += 1

    if len(resume_skills) == 0:
        return 0

    score = (matched / len(resume_skills)) * 100

    return round(score, 2)