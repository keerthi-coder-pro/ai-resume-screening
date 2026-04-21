from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)


class OrganizationOut(BaseModel):
    id: str
    name: str
    slug: str
    created_at: datetime


class JobCreate(BaseModel):
    organization_id: str
    title: str = Field(..., min_length=1, max_length=300)
    description: str = Field(..., min_length=10)


class JobOut(BaseModel):
    id: str
    organization_id: str
    title: str
    description: str
    created_at: datetime


class GeminiInsight(BaseModel):
    fit_score: int | None = Field(None, ge=0, le=100)
    executive_summary: str = ""
    strengths: list[str] = []
    gaps: list[str] = []
    recommendation: str = ""
    interview_focus: list[str] = []


class ScreeningOut(BaseModel):
    id: str
    organization_name: str
    role_title: str
    filename: str
    resume_skills: list[str]
    jd_skills: list[str]
    matched_skills: list[str]
    keyword_match_score: float
    tfidf_score: float = 0
    semantic_score: float = 0
    combined_score: float = 0
    gemini: GeminiInsight | None
    created_at: datetime


class DashboardStats(BaseModel):
    total_screenings: int
    organizations: int
    jobs: int
    gemini_enabled: bool


class JobRecommendationItem(BaseModel):
    job_id: str | None = None
    job_title: str
    match_score: int = Field(..., ge=0, le=100)
    tfidf_score: float = 0
    semantic_score: float = 0
    method: str = "hybrid"
    reasoning: str


class JobRecommendationResponse(BaseModel):
    recommendations: list[JobRecommendationItem]
    notice: str | None = None


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"] = "user"
    content: str = Field(..., min_length=1, max_length=6000)


class HRChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=6000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=24)


class HRChatResponse(BaseModel):
    reply: str = Field(..., max_length=12000)


class HealthOut(BaseModel):
    ok: bool
    database: str
    gemini_configured: bool


class ScreeningListItem(BaseModel):
    id: str
    organization_name: str
    role_title: str
    filename: str
    keyword_match_score: float
    tfidf_score: float = 0
    semantic_score: float = 0
    combined_score: float = 0
    gemini_fit: int | None
    recommendation: str
    created_at: datetime
