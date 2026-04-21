import json
import re
from typing import Any
from urllib import error, request

from google import genai
from google.genai import types

from config import get_settings
from schemas import GeminiInsight

SYSTEM_INSTRUCTION = """You are a senior technical recruiter and hiring manager for software companies.
Analyze the resume against the job description. Respond with JSON matching the provided schema only.
Be fair, evidence-based, and avoid bias. Focus on role fit for software engineering, product, data, DevOps, and related roles."""

HR_CHAT_SYSTEM = """You are HireAtlas Copilot, an assistant embedded in the HireAtlas recruiting workspace.
Help HR and hiring managers interpret screening signals (keyword overlap, TF-IDF, semantic similarity, hybrid score, and optional AI fit summaries), run fair and structured interviews, and use the product effectively.
Be concise, professional, and practical. Do not invent candidate data you have not been given.
Do not provide advice that could enable discrimination or unlawful hiring practices; encourage consistent, job-related criteria."""


def _parse_json_text(text: str) -> dict[str, Any] | None:
    if not text:
        return None

    text = text.strip()

    # Remove markdown code blocks if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        print("JSON PARSE ERROR:", e)
        print("RAW RESPONSE:", text[:500])
        return None


def _openrouter_chat_json(system_instruction: str, user_prompt: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.openrouter_api_key:
        print("OpenRouter API key missing.")
        return None

    payload = {
        "model": settings.openrouter_model,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.35,
        "response_format": {"type": "json_object"},
    }
    req = request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_site_name,
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=45) as resp:
            raw = resp.read().decode("utf-8")
            body = json.loads(raw)
            content = (
                body.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            return _parse_json_text(content)
    except error.HTTPError as exc:
        try:
            msg = exc.read().decode("utf-8")
        except Exception:
            msg = str(exc)
        print("OPENROUTER ERROR:", msg[:400])
        return None
    except Exception as exc:
        print("OPENROUTER ERROR:", str(exc))
        return None


def _ollama_chat_json(system_instruction: str, user_prompt: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.ollama_model:
        print("Ollama model missing.")
        return None
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.35},
    }
    base = (settings.ollama_base_url or "http://127.0.0.1:11434").rstrip("/")
    req = request.Request(
        f"{base}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            body = json.loads(raw)
            content = body.get("message", {}).get("content", "")
            return _parse_json_text(content)
    except error.HTTPError as exc:
        try:
            msg = exc.read().decode("utf-8")
        except Exception:
            msg = str(exc)
        print("OLLAMA ERROR:", msg[:400])
        return None
    except Exception as exc:
        print("OLLAMA ERROR:", str(exc))
        return None


def _analyze_with_gemini(resume_text: str, job_description: str) -> GeminiInsight | None:
    settings = get_settings()

    if not settings.gemini_api_key:
        print("Gemini API key missing. Check your .env file.")
        return None

    # Trim inputs (Gemini limits)
    resume_text = (resume_text or "")[:24000]
    job_description = (job_description or "")[:12000]

    prompt = f"""Job description:
{job_description}

Resume text:
{resume_text}
"""

    try:
        client = genai.Client(api_key=settings.gemini_api_key)

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.35,
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_json_schema=GeminiInsight.model_json_schema(),
            ),
        )

        raw = response.text or ""

        if not raw:
            print("Empty response from Gemini")
            return None

        data = _parse_json_text(raw)

        if not data:
            print("Failed to parse Gemini JSON response")
            return None

        # Normalize fit score
        fit = data.get("fit_score")
        if fit is not None:
            try:
                fit = max(0, min(100, int(fit)))
            except (TypeError, ValueError):
                fit = None

        return GeminiInsight(
            fit_score=fit,
            executive_summary=str(data.get("executive_summary") or "")[:2000],
            strengths=list(data.get("strengths") or [])[:20],
            gaps=list(data.get("gaps") or [])[:20],
            recommendation=str(data.get("recommendation") or "")[:64],
            interview_focus=list(data.get("interview_focus") or [])[:15],
        )

    except Exception as e:
        print("GEMINI ERROR:", str(e))
        return None


def _analyze_with_openrouter(resume_text: str, job_description: str) -> GeminiInsight | None:
    prompt = f"""Return strict JSON object with keys:
- fit_score (0-100 int)
- executive_summary (string)
- strengths (string array)
- gaps (string array)
- recommendation (string)
- interview_focus (string array)

Job description:
{(job_description or "")[:12000]}

Resume text:
{(resume_text or "")[:24000]}
"""
    data = _openrouter_chat_json(SYSTEM_INSTRUCTION, prompt)
    if not data:
        return None
    fit = data.get("fit_score")
    if fit is not None:
        try:
            fit = max(0, min(100, int(fit)))
        except (TypeError, ValueError):
            fit = None
    return GeminiInsight(
        fit_score=fit,
        executive_summary=str(data.get("executive_summary") or "")[:2000],
        strengths=list(data.get("strengths") or [])[:20],
        gaps=list(data.get("gaps") or [])[:20],
        recommendation=str(data.get("recommendation") or "")[:64],
        interview_focus=list(data.get("interview_focus") or [])[:15],
    )


def _analyze_with_ollama(resume_text: str, job_description: str) -> GeminiInsight | None:
    prompt = f"""Return strict JSON object with keys:
- fit_score (0-100 int)
- executive_summary (string)
- strengths (string array)
- gaps (string array)
- recommendation (string)
- interview_focus (string array)

Job description:
{(job_description or "")[:12000]}

Resume text:
{(resume_text or "")[:24000]}
"""
    data = _ollama_chat_json(SYSTEM_INSTRUCTION, prompt)
    if not data:
        return None
    fit = data.get("fit_score")
    if fit is not None:
        try:
            fit = max(0, min(100, int(fit)))
        except (TypeError, ValueError):
            fit = None
    return GeminiInsight(
        fit_score=fit,
        executive_summary=str(data.get("executive_summary") or "")[:2000],
        strengths=list(data.get("strengths") or [])[:20],
        gaps=list(data.get("gaps") or [])[:20],
        recommendation=str(data.get("recommendation") or "")[:64],
        interview_focus=list(data.get("interview_focus") or [])[:15],
    )


def analyze_with_gemini(resume_text: str, job_description: str) -> GeminiInsight | None:
    provider = get_settings().ai_provider_normalized
    if provider == "ollama":
        return _analyze_with_ollama(resume_text, job_description)
    if provider == "openrouter":
        return _analyze_with_openrouter(resume_text, job_description)
    if provider == "gemini":
        return _analyze_with_gemini(resume_text, job_description)
    return None

def recommend_jobs_with_gemini(resume_text: str, available_jobs: list[Any]) -> list[Any]:
    settings = get_settings()
    provider = settings.ai_provider_normalized

    if provider == "ollama":
        jobs_context = []
        for j in available_jobs:
            jobs_context.append(f"ID: {j.id}\nTitle: {j.title}\nDescription: {j.description}\n---")
        jobs_str = "\n".join(jobs_context)
        prompt = f"""Return strict JSON object with key recommendations:
recommendations: array of objects with keys job_id, job_title, match_score (0-100), reasoning.
Pick up to 5 best jobs.

Available Jobs:
{jobs_str}

Resume text:
{(resume_text or "")[:24000]}
"""
        data = _ollama_chat_json(
            "You are an expert technical recruiter. Select the best fitting jobs from the provided list.",
            prompt,
        )
        if not data:
            return []
        return list(data.get("recommendations") or [])[:5]

    if provider == "openrouter":
        jobs_context = []
        for j in available_jobs:
            jobs_context.append(f"ID: {j.id}\nTitle: {j.title}\nDescription: {j.description}\n---")
        jobs_str = "\n".join(jobs_context)
        prompt = f"""Return strict JSON object with key recommendations:
recommendations: array of objects with keys job_id, job_title, match_score (0-100), reasoning.
Pick up to 5 best jobs.

Available Jobs:
{jobs_str}

Resume text:
{(resume_text or "")[:24000]}
"""
        data = _openrouter_chat_json(
            "You are an expert technical recruiter. Select the best fitting jobs from the provided list.",
            prompt,
        )
        if not data:
            return []
        return list(data.get("recommendations") or [])[:5]

    if not settings.gemini_api_key:
        return []

    resume_text = (resume_text or "")[:24000]
    
    jobs_context = []
    for j in available_jobs:
        jobs_context.append(f"ID: {j.id}\nTitle: {j.title}\nDescription: {j.description}\n---")
    jobs_str = "\n".join(jobs_context)

    prompt = f"""Available Jobs:\n{jobs_str}\n\nResume text:\n{resume_text}"""
    
    rec_schema = {
        "type": "OBJECT",
        "properties": {
            "recommendations": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "job_id": {"type": "STRING"},
                        "job_title": {"type": "STRING"},
                        "match_score": {"type": "INTEGER"},
                        "reasoning": {"type": "STRING"}
                    },
                    "required": ["job_id", "job_title", "match_score", "reasoning"]
                }
            }
        },
        "required": ["recommendations"]
    }

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.35,
                system_instruction="You are an expert technical recruiter. Based on the resume provided, match the candidate against the provided active jobs. Pick up to 5 best fitting jobs from the list. Provide a match_score (0-100) and reasoning for each match. Respond strictly with the specified JSON schema.",
                response_mime_type="application/json",
                response_json_schema=rec_schema,
            ),
        )
        raw = response.text or ""
        if not raw: return []
        data = _parse_json_text(raw)
        if not data: return []
        
        return data.get("recommendations", [])
    except Exception as e:
        print("GEMINI REC ERROR:", str(e))
        return []


def _hr_chat_openrouter(message: str, history: list[tuple[str, str]]) -> str | None:
    settings = get_settings()
    if not settings.openrouter_api_key:
        return None
    msgs: list[dict[str, str]] = [{"role": "system", "content": HR_CHAT_SYSTEM}]
    for role, content in history[-12:]:
        r = "user" if role == "user" else "assistant"
        msgs.append({"role": r, "content": content[:6000]})
    msgs.append({"role": "user", "content": message[:6000]})
    payload = {
        "model": settings.openrouter_model,
        "messages": msgs,
        "temperature": 0.45,
    }
    req = request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_site_name,
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            body = json.loads(raw)
            content = (
                body.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            ).strip()
            return content or None
    except Exception as exc:
        print("OPENROUTER HR CHAT ERROR:", str(exc)[:200])
        return None


def _hr_chat_ollama(message: str, history: list[tuple[str, str]]) -> str | None:
    settings = get_settings()
    if not settings.ollama_model:
        return None
    msgs: list[dict[str, str]] = [{"role": "system", "content": HR_CHAT_SYSTEM}]
    for role, content in history[-12:]:
        r = "user" if role == "user" else "assistant"
        msgs.append({"role": r, "content": content[:6000]})
    msgs.append({"role": "user", "content": message[:6000]})
    payload = {
        "model": settings.ollama_model,
        "messages": msgs,
        "stream": False,
        "options": {"temperature": 0.45},
    }
    base = (settings.ollama_base_url or "http://127.0.0.1:11434").rstrip("/")
    req = request.Request(
        f"{base}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=90) as resp:
            raw = resp.read().decode("utf-8")
            body = json.loads(raw)
            text = str(body.get("message", {}).get("content", "")).strip()
            return text or None
    except Exception as exc:
        print("OLLAMA HR CHAT ERROR:", str(exc)[:200])
        return None


def _hr_chat_gemini(message: str, history: list[tuple[str, str]]) -> str | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    lines: list[str] = []
    for role, content in history[-12:]:
        label = "User" if role == "user" else "Assistant"
        lines.append(f"{label}: {content}")
    block = "\n".join(lines)
    prompt = (
        f"Conversation so far:\n{block}\n\nLatest user message:\n{message}"
        if block
        else message
    )
    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.45,
                system_instruction=HR_CHAT_SYSTEM,
            ),
        )
        text = (response.text or "").strip()
        return text or None
    except Exception as exc:
        print("GEMINI HR CHAT ERROR:", str(exc)[:200])
        return None


def hr_assistant_reply(message: str, history: list[tuple[str, str]]) -> str | None:
    provider = get_settings().ai_provider_normalized
    if provider == "ollama":
        return _hr_chat_ollama(message, history)
    if provider == "openrouter":
        return _hr_chat_openrouter(message, history)
    if provider == "gemini":
        return _hr_chat_gemini(message, history)
    return None