from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from pydantic import BaseModel
import datetime
import asyncio
import json
import os

from backend.database import init_db, get_db
from backend.models import RawMessage, JobPost, SystemSettings
from backend.bot import (
    run_bot, run_pipeline,
    pipeline_state, get_logs,
    DEFAULT_JOB_KEYWORDS, DEFAULT_S_TIER, DEFAULT_A_TIER,
)

# ─── Initialize ───
init_db()
app = FastAPI(title="TeleScout")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Setup API ───
ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")

def _is_configured():
    if not os.path.exists(ENV_PATH):
        return False
    return bool(os.getenv('TELEGRAM_API_ID') and os.getenv('TELEGRAM_API_HASH') and os.getenv('PHONE_NUMBER'))

class SetupRequest(BaseModel):
    telegram_api_id: str
    telegram_api_hash: str
    phone_number: str

@app.get("/api/setup")
def check_setup():
    if not _is_configured():
        return {"configured": False}
    return {"configured": True, "phone_number": os.getenv('PHONE_NUMBER')}

@app.post("/api/setup")
def save_setup(body: SetupRequest):
    env_content = f"""# Telegram Configuration
TELEGRAM_API_ID='{body.telegram_api_id}'
TELEGRAM_API_HASH='{body.telegram_api_hash}'
PHONE_NUMBER='{body.phone_number}'
"""
    with open(ENV_PATH, 'w') as f:
        f.write(env_content)
    return {"success": True, "message": "Credentials saved. Restart the server to connect."}

@app.post("/api/logout")
def logout():
    """Clear .env to trigger setup screen on next load."""
    if os.path.exists(ENV_PATH):
        os.remove(ENV_PATH)
    return {"success": True, "message": "Logged out. Restart and reconfigure."}

# ─── Pydantic Models ───
class JobResponse(BaseModel):
    id: int
    tier: int
    title: str
    summary: str
    original_text: str
    source_group: str
    message_date: Optional[datetime.datetime] = None
    matched_at: datetime.datetime
    status: str
    matched_skills: Optional[str] = ""
    industry: Optional[str] = ""
    city: Optional[str] = ""
    class Config:
        from_attributes = True

class SettingsRequest(BaseModel):
    scan_limit: int
    s_tier_keywords: list
    a_tier_keywords: list
    job_keywords: list

# ─── Startup ───
@app.on_event("startup")
async def startup_event():
    if _is_configured():
        asyncio.create_task(run_bot())
    else:
        print("[SETUP] No credentials found. Visit http://localhost:5173 to configure.")

# ─── Helper: Build filtered query ───
def _build_filtered_query(db, tier=0, status="All", period="all", group="", industry="", city="", skill=""):
    query = db.query(JobPost)
    if tier > 0:
        query = query.filter(JobPost.tier == tier)
    if status != "All":
        query = query.filter(JobPost.status == status)
    if group:
        query = query.filter(JobPost.source_group == group)
    if industry:
        query = query.filter(JobPost.industry == industry)
    if city:
        query = query.filter(JobPost.city == city)
    if skill:
        query = query.filter(JobPost.matched_skills.contains(skill))
    now = datetime.datetime.utcnow()
    if period == "today":
        query = query.filter(JobPost.message_date >= now - datetime.timedelta(days=1))
    elif period == "week":
        query = query.filter(JobPost.message_date >= now - datetime.timedelta(weeks=1))
    elif period == "month":
        query = query.filter(JobPost.message_date >= now - datetime.timedelta(days=30))
    return query

# ─── Jobs API ───
@app.get("/api/jobs", response_model=List[JobResponse])
def get_jobs(
    tier: int = 0, status: str = "All", period: str = "all",
    group: str = "", industry: str = "", city: str = "", skill: str = "",
    skip: int = 0, limit: int = 500,
    db: Session = Depends(get_db)
):
    query = _build_filtered_query(db, tier, status, period, group, industry, city, skill)
    return query.order_by(desc(JobPost.message_date)).offset(skip).limit(limit).all()

@app.put("/api/jobs/{job_id}/status")
def update_job_status(job_id: int, body: dict, db: Session = Depends(get_db)):
    job = db.query(JobPost).filter(JobPost.id == job_id).first()
    if job and "status" in body:
        job.status = body["status"]
        db.commit()
        return {"success": True}
    return {"success": False}

# ─── Filter Options API (cascading — respects active filters) ───
@app.get("/api/filters")
def get_filter_options(
    tier: int = 0, period: str = "all",
    group: str = "", industry: str = "", city: str = "", skill: str = "",
    db: Session = Depends(get_db)
):
    base = _build_filtered_query(db, tier=tier, period=period, group=group, industry=industry, city=city, skill=skill)

    groups = sorted(set(r.source_group for r in base.with_entities(JobPost.source_group).distinct() if r.source_group))
    industries = sorted(set(r.industry for r in base.with_entities(JobPost.industry).distinct() if r.industry))
    cities = sorted(set(r.city for r in base.with_entities(JobPost.city).distinct() if r.city))

    skills_set = set()
    for r in base.with_entities(JobPost.matched_skills).all():
        if r.matched_skills:
            for s in r.matched_skills.split(","):
                s = s.strip()
                if s:
                    skills_set.add(s)

    return {
        "groups": groups,
        "industries": industries,
        "cities": cities,
        "skills": sorted(skills_set),
    }

# ─── Stats API (supports filtered counts) ───
@app.get("/api/stats")
def get_stats(
    tier: int = 0, period: str = "all",
    group: str = "", industry: str = "", city: str = "", skill: str = "",
    db: Session = Depends(get_db)
):
    # Base query with all filters EXCEPT tier (we need per-tier counts)
    base = _build_filtered_query(db, tier=0, period=period, group=group, industry=industry, city=city, skill=skill)

    total = base.count()
    tier1 = base.filter(JobPost.tier == 1).count()
    tier2 = base.filter(JobPost.tier == 2).count()
    tier3 = base.filter(JobPost.tier == 3).count()
    raw = db.query(func.count(RawMessage.id)).scalar()

    return {
        "total": total, "tier1": tier1, "tier2": tier2, "tier3": tier3,
        "raw_messages": raw,
    }

# ─── Pipeline API ───
@app.post("/api/scan")
async def trigger_pipeline():
    if pipeline_state["stage"] not in ("idle", "complete"):
        return {"message": "Pipeline already running", "state": pipeline_state}
    asyncio.create_task(run_pipeline())
    return {"message": "Pipeline started (Collect → Score)"}



@app.get("/api/pipeline/status")
def get_pipeline_status():
    return pipeline_state

# ─── Settings API ───
@app.get("/api/settings")
def get_settings(db: Session = Depends(get_db)):
    s = db.query(SystemSettings).first()
    if not s:
        s = SystemSettings(
            system_prompt="",
            scan_limit=2000,
            s_tier_keywords=json.dumps(DEFAULT_S_TIER),
            a_tier_keywords=json.dumps(DEFAULT_A_TIER),
            job_keywords=json.dumps(DEFAULT_JOB_KEYWORDS),
        )
        db.add(s)
        db.commit()
        db.refresh(s)
    return {
        "scan_limit": s.scan_limit,
        "s_tier_keywords": json.loads(s.s_tier_keywords) if s.s_tier_keywords is not None else DEFAULT_S_TIER,
        "a_tier_keywords": json.loads(s.a_tier_keywords) if s.a_tier_keywords is not None else DEFAULT_A_TIER,
        "job_keywords": json.loads(s.job_keywords) if s.job_keywords is not None else DEFAULT_JOB_KEYWORDS,
    }

def background_rescore_task():
    from backend.database import SessionLocal
    from backend.bot import score_message, pipeline_state
    
    pipeline_state["stage"] = "scoring"
    pipeline_state["progress"] = "Re-scoring existing jobs with new settings..."
    
    db = SessionLocal()
    try:
        from backend.models import RawMessage, JobPost
        all_raw = db.query(RawMessage).all()
        existing_jobs = {j.message_hash: j.status for j in db.query(JobPost).all()}
        db.query(JobPost).delete()
        
        matches = 0
        for msg in all_raw:
            result = score_message(msg.text)
            msg.is_candidate = result["is_job"]
            msg.is_processed = True
            
            if result["is_job"]:
                db.add(JobPost(
                    tier=result["tier"], title=result["title"],
                    summary=f"Matched: {', '.join(result['skills'][:5]) if result['skills'] else 'General'}",
                    original_text=msg.text, source_group=msg.group_name,
                    message_date=msg.message_date, message_hash=msg.message_hash,
                    matched_skills=",".join(result["skills"][:8]),
                    industry=result.get("industry", ""), city=result.get("city", ""),
                    status=existing_jobs.get(msg.message_hash, "New")
                ))
                matches += 1
        db.commit()
    except Exception as e:
        print(f"Rescore error: {e}")
    finally:
        db.close()
        pipeline_state["stage"] = "complete"
        pipeline_state["progress"] = "Done"

@app.put("/api/settings")
def update_settings(body: SettingsRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    s = db.query(SystemSettings).first()
    if not s:
        s = SystemSettings()
        db.add(s)
    s.scan_limit = body.scan_limit
    s.s_tier_keywords = json.dumps(body.s_tier_keywords)
    s.a_tier_keywords = json.dumps(body.a_tier_keywords)
    s.job_keywords = json.dumps(body.job_keywords)
    db.commit()
    background_tasks.add_task(background_rescore_task)
    return {"success": True}

# ─── Logs API ───
@app.get("/api/logs")
def get_bot_logs():
    return {"logs": get_logs()}
