import re
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db import close_db, get_client, get_db
from resume_parser import extract_text_from_pdf as extract_text
from schemas import (
    DashboardStats,
    GeminiInsight,
    HealthOut,
    HRChatRequest,
    HRChatResponse,
    JobCreate,
    JobOut,
    JobRecommendationResponse,
    JobRecommendationItem,
    OrganizationCreate,
    OrganizationOut,
    ScreeningListItem,
    ScreeningOut,
)
from services.gemini_service import analyze_with_gemini, hr_assistant_reply, recommend_jobs_with_gemini
from services.embeddings import semantic_score
from services.ml_model import ml_score
from skill_extractor import extract_skills
from skill_matcher import match_skills


MIN_RESUME_TEXT_CHARS = 50


def _extract_resume_text_from_bytes(contents: bytes, filename: str | None) -> str:
    suffix = ".pdf"
    if filename and "." in filename:
        sfx = "." + filename.rsplit(".", 1)[-1].lower()
        if sfx == ".pdf":
            suffix = sfx
    path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            path = tmp.name
        return extract_text(path)
    finally:
        if path:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass


def slugify(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "org"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.database_mode == "mongo":
        _ = get_client()[settings.mongodb_db]
    yield
    if settings.database_mode == "mongo":
        await close_db()


app = FastAPI(
    title="HireAtlas API",
    description="Enterprise resume intelligence: screening, persistence, and Gemini analysis.",
    version="1.0.0",
    lifespan=lifespan,
)

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def oid_str(oid: ObjectId | str) -> str:
    return str(oid)


@app.get("/api/v1/health", response_model=HealthOut)
async def health():
    settings = get_settings()
    if settings.database_mode == "local":
        try:
            await get_db().command("ping")
            db_ok = "local_json"
        except Exception:
            db_ok = "error"
        return HealthOut(
            ok=db_ok == "local_json",
            database=db_ok,
            gemini_configured=settings.ai_configured,
        )
    db_ok = "unknown"
    try:
        await get_db().command("ping")
        db_ok = "connected"
    except Exception:
        db_ok = "error"
    return HealthOut(
        ok=db_ok == "connected",
        database=db_ok,
        gemini_configured=settings.ai_configured,
    )


@app.get("/api/v1/stats", response_model=DashboardStats)
async def stats():
    db = get_db()
    total_screenings = await db.screenings.count_documents({})
    organizations = await db.organizations.count_documents({})
    jobs = await db.jobs.count_documents({})
    settings = get_settings()
    return DashboardStats(
        total_screenings=total_screenings,
        organizations=organizations,
        jobs=jobs,
        gemini_enabled=settings.ai_configured,
    )


@app.post("/api/v1/organizations", response_model=OrganizationOut)
async def create_organization(body: OrganizationCreate):
    db = get_db()
    slug = slugify(body.name)
    existing = await db.organizations.find_one({"slug": slug})
    if existing:
        return OrganizationOut(
            id=oid_str(existing["_id"]),
            name=existing["name"],
            slug=existing["slug"],
            created_at=existing["created_at"],
        )
    now = datetime.now(timezone.utc)
    doc = {"name": body.name.strip(), "slug": slug, "created_at": now}
    result = await db.organizations.insert_one(doc)
    return OrganizationOut(
        id=oid_str(result.inserted_id),
        name=doc["name"],
        slug=slug,
        created_at=now,
    )


@app.post("/api/v1/jobs", response_model=JobOut)
async def create_job(body: JobCreate):
    db = get_db()
    settings = get_settings()
    if settings.database_mode == "mongo":
        try:
            org_oid = ObjectId(body.organization_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Invalid organization id") from exc
        org = await db.organizations.find_one({"_id": org_oid})
    else:
        org = await db.organizations.find_one({"_id": body.organization_id})
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    now = datetime.now(timezone.utc)
    doc = {
        "organization_id": body.organization_id,
        "title": body.title.strip(),
        "description": body.description.strip(),
        "created_at": now,
    }
    result = await db.jobs.insert_one(doc)
    return JobOut(
        id=oid_str(result.inserted_id),
        organization_id=body.organization_id,
        title=doc["title"],
        description=doc["description"],
        created_at=now,
    )


@app.get("/api/v1/jobs", response_model=list[JobOut])
async def list_jobs(organization_id: str | None = None):
    if organization_id and get_settings().database_mode == "mongo":
        try:
            ObjectId(organization_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Invalid organization id") from exc
    db = get_db()
    
    query = {}
    if organization_id:
        query["organization_id"] = organization_id
        
    cursor = db.jobs.find(query).sort("created_at", -1).limit(100)
    out: list[JobOut] = []
    async for j in cursor:
        out.append(
            JobOut(
                id=oid_str(j["_id"]),
                organization_id=j["organization_id"],
                title=j["title"],
                description=j["description"],
                created_at=j["created_at"],
            )
        )
    return out


@app.get("/api/v1/screenings", response_model=list[ScreeningListItem])
async def list_screenings(limit: int = 50, job_id: str | None = None):
    if limit > 200:
        limit = 200
    db = get_db()
    query = {}
    if job_id:
        query["job_id"] = job_id
    if get_settings().database_mode == "local":
        cursor = db.screenings.find(query).sort("combined_score", -1).limit(limit)
    else:
        cursor = db.screenings.find(query).sort([("combined_score", -1), ("gemini.fit_score", -1)]).limit(limit)
    items: list[ScreeningListItem] = []
    async for s in cursor:
        g = s.get("gemini") or {}
        fit = g.get("fit_score") if isinstance(g, dict) else None
        rec = (g.get("recommendation") or "") if isinstance(g, dict) else ""
        items.append(
            ScreeningListItem(
                id=oid_str(s["_id"]),
                organization_name=s.get("organization_name", ""),
                role_title=s.get("role_title", ""),
                filename=s.get("filename", ""),
                keyword_match_score=float(s.get("keyword_match_score", 0)),
                tfidf_score=float(s.get("tfidf_score", 0)),
                semantic_score=float(s.get("semantic_score", 0)),
                combined_score=float(s.get("combined_score", 0)),
                gemini_fit=int(fit) if fit is not None else None,
                recommendation=str(rec)[:64],
                created_at=s["created_at"],
            )
        )
    return items


@app.post("/api/v1/screenings/analyze", response_model=ScreeningOut)
async def analyze_screening(
    file: UploadFile = File(...),
    company_name: str = Form(...),
    role_title: str = Form(...),
    job_description: str = Form(...),
):
    if not job_description or len(job_description.strip()) < 20:
        raise HTTPException(status_code=400, detail="Job description must be at least 20 characters.")

    company_name = company_name.strip() or "Unnamed organization"
    role_title = role_title.strip() or "Open role"

    db = get_db()
    slug = slugify(company_name)
    org = await db.organizations.find_one({"slug": slug})
    if not org:
        now = datetime.now(timezone.utc)
        ins = await db.organizations.insert_one(
            {"name": company_name, "slug": slug, "created_at": now}
        )
        org = await db.organizations.find_one({"_id": ins.inserted_id})
    org_id = oid_str(org["_id"])

    now = datetime.now(timezone.utc)
    job_doc = {
        "organization_id": org_id,
        "title": role_title,
        "description": job_description.strip(),
        "created_at": now,
    }
    job_ins = await db.jobs.insert_one(job_doc)
    job_id = oid_str(job_ins.inserted_id)

    contents = await file.read()
    resume_text = _extract_resume_text_from_bytes(contents, file.filename)
    if len(resume_text.strip()) < MIN_RESUME_TEXT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not extract enough readable text from this PDF. "
                "Use a text-based PDF export (not a scanned image). "
                "If this is a scan, run OCR first, then export as PDF."
            ),
        )
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(job_description)
    matched = sorted(set(resume_skills) & set(jd_skills))
    keyword_score = float(match_skills(resume_skills, job_description))
    tfidf = float(ml_score(resume_text, job_description))
    semantic = float(semantic_score(resume_text, job_description))
    combined = round((0.25 * keyword_score) + (0.35 * tfidf) + (0.40 * semantic), 2)

    gemini: GeminiInsight | None = analyze_with_gemini(resume_text, job_description)

    screening_doc: dict[str, Any] = {
        "organization_id": org_id,
        "organization_name": org["name"],
        "job_id": job_id,
        "role_title": role_title,
        "filename": file.filename or "resume.pdf",
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "matched_skills": matched,
        "keyword_match_score": round(keyword_score, 2),
        "tfidf_score": tfidf,
        "semantic_score": semantic,
        "combined_score": combined,
        "gemini": gemini.model_dump() if gemini else None,
        "created_at": now,
    }
    scr = await db.screenings.insert_one(screening_doc)
    screening_doc["_id"] = scr.inserted_id

    return ScreeningOut(
        id=oid_str(screening_doc["_id"]),
        organization_name=screening_doc["organization_name"],
        role_title=screening_doc["role_title"],
        filename=screening_doc["filename"],
        resume_skills=screening_doc["resume_skills"],
        jd_skills=screening_doc["jd_skills"],
        matched_skills=screening_doc["matched_skills"],
        keyword_match_score=screening_doc["keyword_match_score"],
        tfidf_score=screening_doc["tfidf_score"],
        semantic_score=screening_doc["semantic_score"],
        combined_score=screening_doc["combined_score"],
        gemini=gemini,
        created_at=now,
    )


@app.post("/api/v1/recommendations", response_model=JobRecommendationResponse)
async def job_recommendations(file: UploadFile = File(...)):
    db = get_db()

    contents = await file.read()
    resume_text = _extract_resume_text_from_bytes(contents, file.filename)
    if len(resume_text.strip()) < MIN_RESUME_TEXT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not extract enough readable text from this PDF. "
                "Use a text-based PDF export (not a scanned image)."
            ),
        )

    # Retrieve active jobs from the backend
    cursor = db.jobs.find({}).sort("created_at", -1).limit(50)
    jobs: list[JobOut] = []
    async for j in cursor:
        jobs.append(
            JobOut(
                id=oid_str(j["_id"]),
                organization_id=j["organization_id"],
                title=j["title"],
                description=j["description"],
                created_at=j["created_at"],
            )
        )

    if not jobs:
        return JobRecommendationResponse(
            recommendations=[],
            notice=(
                "No active jobs are on file yet. Run a screening from "
                "\"New screening\" to create a role, then return here to match candidates."
            ),
        )

    scored: list[dict[str, Any]] = []
    for j in jobs:
        tfidf = float(ml_score(resume_text, j.description))
        semantic = float(semantic_score(resume_text, j.description))
        blended = round((0.45 * tfidf) + (0.55 * semantic), 2)
        scored.append(
            {
                "job_id": j.id,
                "job_title": j.title,
                "tfidf_score": tfidf,
                "semantic_score": semantic,
                "match_score": int(round(blended)),
                "method": "semantic+tfidf",
                "reasoning": (
                    f"Hybrid score from semantic embedding similarity ({semantic:.2f}%) "
                    f"and TF-IDF cosine similarity ({tfidf:.2f}%)."
                ),
            }
        )

    scored.sort(key=lambda x: x["match_score"], reverse=True)
    base_top = scored[:5]

    # If Gemini is available, enrich top jobs with LLM reasoning while keeping deterministic scores.
    recs = recommend_jobs_with_gemini(resume_text, jobs)
    rec_by_id = {str(r.get("job_id")): r for r in recs if r.get("job_id")}
    items: list[JobRecommendationItem] = []
    for row in base_top:
        llm_row = rec_by_id.get(row["job_id"])
        if llm_row:
            row["reasoning"] = str(llm_row.get("reasoning") or row["reasoning"])[:600]
            row["method"] = "semantic+tfidf+gemini"
        items.append(JobRecommendationItem(**row))

    return JobRecommendationResponse(recommendations=items)


@app.post("/api/v1/chat/hr", response_model=HRChatResponse)
async def hr_chat(body: HRChatRequest):
    settings = get_settings()
    if not settings.ai_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Copilot needs a configured AI provider. Set AI_PROVIDER to gemini, openrouter, or ollama "
                "and add the matching credentials in the backend environment."
            ),
        )
    hist = [(t.role, t.content.strip()) for t in body.history if t.content.strip()]
    reply = hr_assistant_reply(body.message.strip(), hist)
    if not reply:
        raise HTTPException(
            status_code=502,
            detail="The assistant could not return a response. Check API keys, quotas, and network connectivity.",
        )
    return HRChatResponse(reply=reply[:12000])


@app.get("/")
def root():
    return {"service": "HireAtlas API", "docs": "/docs", "health": "/api/v1/health"}
