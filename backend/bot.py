import os
import re
import asyncio
import json
import hashlib
import time
import collections
import threading
from telethon import TelegramClient, events
from dotenv import load_dotenv
from backend.database import SessionLocal
from backend.models import RawMessage, JobPost, SystemSettings

load_dotenv()

# ─── In-memory log buffer ───
_log_lock = threading.Lock()
_log_buffer = collections.deque(maxlen=500)

def log(msg: str):
    print(msg)
    with _log_lock:
        _log_buffer.append(f"[{time.strftime('%H:%M:%S')}] {msg}")

def get_logs() -> list:
    with _log_lock:
        return list(_log_buffer)

# ─── Config ───
API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE_NUMBER = os.getenv('PHONE_NUMBER')


client = TelegramClient('my_session', API_ID, API_HASH)



# ════════════════════════════════════════════════════════════
# DEFAULT KEYWORD LISTS (used when DB has no custom keywords)
# ════════════════════════════════════════════════════════════

DEFAULT_JOB_KEYWORDS = [
    "hiring", "vacancy", "vacancies", "job", "jobs",
    "position", "apply", "required", "opening",
    "looking for", "opportunity", "recruit", "recruitment",
    "candidate", "resume", "cv", "interview",
    "full time", "part time", "freelance",
    "remote", "onsite", "join our team", "join us", "salary",
    "مطلوب", "وظيفة", "وظائف", "توظيف", "فرصة عمل", "فرص عمل",
    "شاغر", "شواغر", "راتب", "رواتب", "خبرة",
    "سيرة ذاتية", "نبحث عن", "تعيين", "تعيينات",
    "ارسال", "إرسال", "للتقديم", "التقديم",
    "send cv", "send resume", "apply now",
]

DEFAULT_S_TIER = [
    # Data & Reporting
    "data analyst", "data analysis", "data specialist",
    "reporting analyst", "reporting specialist", "reporting officer",
    "data reporting",
    # MIS
    "MIS", "management information", "information system analyst",
    # BI
    "BI analyst", "BI developer", "BI specialist", "BI engineer",
    "business intelligence", "power bi", "tableau developer",
    "dashboard developer", "dashboard analyst",
    # Marketing (mid-senior)
    "marketing manager", "marketing director", "marketing lead",
    "marketing specialist", "marketing analyst", "marketing coordinator",
    "digital marketing manager", "digital marketing specialist",
    "marketing analysis", "market research",
    "social media manager", "social media specialist",
    "media buyer", "media buying",
    "brand manager", "content manager", "content strategist",
    "SEO specialist", "SEO manager", "CRM specialist", "CRM manager",
    # Business Development
    "business development manager", "business development lead",
    "business development specialist", "business development executive",
    "BDM", "biz dev",
    "partnership manager", "strategic planning",
    # Banking & Finance (mid-senior)
    "banking officer", "bank manager", "banking analyst",
    "financial analyst", "finance manager", "finance officer",
    "risk analyst", "risk manager", "compliance officer",
    "credit analyst", "treasury", "auditor", "audit",
    "fintech",
    # Coordination
    "project manager", "project coordinator", "program manager",
    "international coordinator", "operations coordinator",
    "coordinator", "منسق", "تنسيق",
    # IT Management
    "IT manager", "IT director", "IT lead", "IT head",
    "technical solution", "technical lead", "technical manager",
    "technical consultant", "solution architect",
    # Automation & AI
    "automation engineer", "automation specialist",
    "AI specialist", "AI engineer", "RPA developer",
    # Arabic exact role matches
    "محلل بيانات", "محلل مالي", "محلل أعمال",
    "مدير تسويق", "مدير مشاريع", "مدير مالي", "مدير تقنية", "مدير عمليات",
    "مسؤول تسويق", "مسؤول تحليل", "مسؤول تقارير", "مسؤول بيانات",
    "أخصائي تقارير", "أخصائي بيانات", "أخصائي تسويق", "أخصائي تحليل",
]

DEFAULT_A_TIER = [
    # Data (lower level)
    "data entry", "data processing", "data clerk",
    # IT (support level)
    "IT support", "IT admin", "IT officer", "help desk",
    "system admin", "network admin", "network engineer",
    "technical support",
    # Marketing (junior)
    "marketing", "campaign", "email marketing",
    # Finance (junior)
    "accountant", "accounting", "محاسب",
    # Sales (adjacent to biz dev)
    "sales representative", "sales executive", "sales officer",
    "account manager", "account executive", "client relations",
    # Admin with relevant overlap
    "admin assistant", "executive assistant",
    "office manager", "office coordinator",
    # Operations / Logistics
    "operations officer", "logistics officer",
    "supply chain", "procurement",
    # Arabic lower-level matches
    "موظف تسويق", "موظف مبيعات", "موظف بيانات",
    "موظفة تسويق", "موظفة مبيعات", "موظفة بيانات",
    "كاتب بيانات", "مدخل بيانات",
]

# ════════════════════════════════════════════════════════════
# INDUSTRY DETECTION
# ════════════════════════════════════════════════════════════
INDUSTRY_PATTERNS = {
    "Banking & Finance": [r'\bbank', r'\bfinance', r'\bfinancial', r'\bfintech', r'\binsurance', r'مصرف', r'بنك', r'مالي'],
    "IT & Technology": [r'\bit\b', r'\btech', r'\bsoftware', r'\bdevelop', r'\bprogramm', r'تقنية', r'تكنولوجيا'],
    "Marketing & Advertising": [r'\bmarketing\b', r'\badvertis', r'\bmedia\b', r'\bbrand', r'تسويق'],
    "Data & Analytics": [r'\bdata\b', r'\banalytics\b', r'\banalysis\b', r'\bbi\b', r'بيانات', r'تحليل'],
    "Healthcare": [r'\bhospital', r'\bmedic', r'\bhealth', r'\bpharm', r'\bclinic', r'مستشفى', r'طب', r'صيدل'],
    "Education": [r'\bschool', r'\buniversity', r'\beducat', r'\bteach', r'\btraining', r'تعليم', r'مدرسة', r'جامعة'],
    "Oil & Gas": [r'\boil\b', r'\bgas\b', r'\bpetrol', r'\benergy', r'نفط', r'غاز', r'طاقة'],
    "Telecom": [r'\btelecom', r'اتصالات', r'\bزين\b', r'\bآسيا?سيل'],
    "Construction": [r'\bconstruct', r'\bengineering\b', r'\bbuilding\b', r'بناء', r'هندس', r'إعمار'],
    "Retail & Sales": [r'\bretail', r'\bsales\b', r'مبيعات', r'تجزئة'],
    "Logistics": [r'\blogistic', r'\bsupply\s?chain', r'\bwarehouse', r'لوجست', r'مخازن', r'شحن'],
    "Government": [r'\bgovern', r'\bministry', r'حكوم', r'وزارة'],
    "NGO & Humanitarian": [r'\bngo\b', r'\bun\b', r'\bunhcr\b', r'\bunicef\b', r'\bundp\b', r'منظمة', r'إنسان'],
    "Real Estate": [r'\breal\s?estate', r'\bproperty', r'عقار'],
    "Manufacturing": [r'\bmanufact', r'\bfactory', r'\bproduction', r'مصنع', r'إنتاج'],
    "Hospitality": [r'\bhotel', r'\brestaurant', r'\bhospitality', r'\btourism', r'فندق', r'سياحة'],
}
_industry_compiled = {k: [re.compile(p, re.IGNORECASE) for p in v] for k, v in INDUSTRY_PATTERNS.items()}

# ════════════════════════════════════════════════════════════
# CITY / LOCATION DETECTION
# ════════════════════════════════════════════════════════════
CITY_PATTERNS = {
    # Iraq
    "Baghdad": [r'\bbaghdad\b', r'بغداد'],
    "Erbil": [r'\berbil\b', r'\barvil\b', r'\birbil\b', r'أربيل', r'اربيل', r'هولير'],
    "Basra": [r'\bbasra\b', r'البصرة', r'بصرة'],
    "Sulaymaniyah": [r'\bsulaiman', r'\bsulaymaniy', r'السليمانية', r'سليمانية'],
    "Mosul": [r'\bmosul\b', r'الموصل', r'موصل'],
    "Najaf": [r'\bnajaf\b', r'النجف', r'نجف'],
    "Karbala": [r'\bkarbala\b', r'كربلاء'],
    "Kirkuk": [r'\bkirkuk\b', r'كركوك'],
    "Duhok": [r'\bduhok\b', r'\bdahuk\b', r'دهوك'],
    "Nasiriyah": [r'\bnasiriy', r'الناصرية'],
    "Hillah": [r'\bhillah?\b', r'\bbabil\b', r'الحلة', r'بابل'],
    # Gulf
    "Dubai": [r'\bdubai\b', r'دبي'],
    "Abu Dhabi": [r'\babu\s?dhabi\b', r'أبوظبي', r'ابوظبي'],
    "Riyadh": [r'\briyadh\b', r'الرياض'],
    "Jeddah": [r'\bjeddah\b', r'\bjiddah\b', r'جدة'],
    "Doha": [r'\bdoha\b', r'الدوحة'],
    "Kuwait City": [r'\bkuwait\b', r'الكويت'],
    "Muscat": [r'\bmuscat\b', r'مسقط'],
    "Manama": [r'\bmanama\b', r'\bbahrain\b', r'المنامة', r'البحرين'],
    # Turkey
    "Istanbul": [r'\bistanbul\b', r'إسطنبول', r'اسطنبول'],
    "Ankara": [r'\bankara\b', r'أنقرة'],
    "Antalya": [r'\bantalya\b', r'أنطاليا'],
    # Jordan / Lebanon / Egypt
    "Amman": [r'\bamman\b', r'عمان'],
    "Beirut": [r'\bbeirut\b', r'بيروت'],
    "Cairo": [r'\bcairo\b', r'القاهرة'],
    "Alexandria": [r'\balexandria\b', r'الإسكندرية'],
    # Remote
    "Remote": [r'\bremote\b', r'\bwork\s?from\s?home\b', r'\bwfh\b', r'عن بعد', r'عمل عن بعد', r'\bhybrid\b'],
}
_city_compiled = {k: [re.compile(p, re.IGNORECASE) for p in v] for k, v in CITY_PATTERNS.items()}


# ════════════════════════════════════════════════════════════
# SCORING ENGINE — Cached patterns, role-based tiering
# ════════════════════════════════════════════════════════════

# Keyword cache to avoid rebuilding patterns on every call
_keyword_cache = {"hash": None, "job": [], "s": [], "a": [], "s_kw": [], "a_kw": []}

def _get_cached_patterns():
    """Load and cache compiled patterns. Only rebuilds when settings change."""
    job_kw, s_tier, a_tier = _load_keywords()
    cache_hash = hash(str(job_kw) + str(s_tier) + str(a_tier))
    
    if _keyword_cache["hash"] != cache_hash:
        _keyword_cache["hash"] = cache_hash
        _keyword_cache["job"] = _build_patterns(job_kw)
        _keyword_cache["s"] = _build_patterns(s_tier)
        _keyword_cache["a"] = _build_patterns(a_tier)
        _keyword_cache["s_kw"] = s_tier
        _keyword_cache["a_kw"] = a_tier
    
    return _keyword_cache


def _load_keywords():
    """Load keywords from DB settings, falling back to defaults."""
    try:
        db = SessionLocal()
        s = db.query(SystemSettings).first()
        db.close()
        if s:
            job_kw = json.loads(s.job_keywords) if s.job_keywords is not None else DEFAULT_JOB_KEYWORDS
            s_tier = json.loads(s.s_tier_keywords) if s.s_tier_keywords is not None else DEFAULT_S_TIER
            a_tier = json.loads(s.a_tier_keywords) if s.a_tier_keywords is not None else DEFAULT_A_TIER
            return (job_kw, s_tier, a_tier)
    except Exception:
        pass
    return DEFAULT_JOB_KEYWORDS, DEFAULT_S_TIER, DEFAULT_A_TIER


def _build_patterns(keyword_list):
    """Build regex patterns from simple keyword strings."""
    patterns = []
    for kw in keyword_list:
        kw = kw.strip()
        if not kw:
            continue
        if '\\b' in kw or '\\s' in kw or '(?:' in kw:
            try:
                patterns.append(re.compile(kw, re.IGNORECASE))
            except re.error:
                pass
        else:
            escaped = re.escape(kw)
            if any('\u0600' <= c <= '\u06FF' for c in kw):
                patterns.append(re.compile(escaped, re.IGNORECASE))
            else:
                patterns.append(re.compile(r'\b' + escaped + r'\b', re.IGNORECASE))
    return patterns


def detect_industry(text: str) -> str:
    """Detect the most likely industry from text."""
    best = ""
    best_count = 0
    for industry, patterns in _industry_compiled.items():
        count = sum(1 for p in patterns if p.search(text))
        if count > best_count:
            best_count = count
            best = industry
    return best


def detect_city(text: str) -> str:
    """Detect the first matching city/location from text."""
    for city, patterns in _city_compiled.items():
        for p in patterns:
            if p.search(text):
                return city
    return ""


def score_message(text: str) -> dict:
    """Role-based tiering with cached DB-configurable keywords."""
    cache = _get_cached_patterns()
    
    # Step 1: Is this a job post?
    job_hits = sum(1 for p in cache["job"] if p.search(text))
    if job_hits < 1:
        return {"score": 0, "tier": 0, "title": "", "skills": [], "industry": "", "city": "", "is_job": False}

    # Step 2: Detect metadata
    industry = detect_industry(text)
    city = detect_city(text)

    # Step 3: Check S-tier (Perfect Match)
    s_matches = [kw for kw, p in zip(cache["s_kw"], cache["s"]) if p.search(text)]
    if s_matches:
        title = extract_title(text)
        return {
            "score": len(s_matches) * 10 + job_hits,
            "tier": 1,
            "title": title,
            "skills": s_matches[:8],
            "industry": industry,
            "city": city,
            "is_job": True,
        }

    # Step 4: Check A-tier (Strong Match)
    a_matches = [kw for kw, p in zip(cache["a_kw"], cache["a"]) if p.search(text)]
    if a_matches:
        title = extract_title(text)
        return {
            "score": len(a_matches) * 5 + job_hits,
            "tier": 2,
            "title": title,
            "skills": a_matches[:8],
            "industry": industry,
            "city": city,
            "is_job": True,
        }

    # Step 5: B-tier (Potential) — job post but no role match
    if job_hits >= 2:
        title = extract_title(text)
        return {
            "score": job_hits,
            "tier": 3,
            "title": title,
            "skills": [],
            "industry": industry,
            "city": city,
            "is_job": True,
        }

    return {"score": job_hits, "tier": 0, "title": "", "skills": [], "industry": "", "city": "", "is_job": False}


def extract_title(text: str) -> str:
    """Extract a job title from the message text."""
    lines = text.strip().split('\n')
    title_patterns = [
        r'(?:job\s*(?:title|position)?)\s*[:：]\s*(.+)',
        r'(?:position|role|vacancy)\s*[:：]\s*(.+)',
        r'(?:looking for|hiring|need)\s+(?:a\s+)?(.+?)(?:\.|,|\n|$)',
        r'(?:مطلوب)\s+(.+?)(?:\.|,|\n|$)',
        r'(?:وظيفة)\s*[:：]?\s*(.+?)(?:\.|,|\n|$)',
    ]
    for p in title_patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            title = m.group(1).strip()[:80]
            if len(title) > 5:
                return title
    for line in lines[:3]:
        line = line.strip()
        if 10 < len(line) < 80 and not line.startswith('http'):
            return line
    return text.strip()[:60] + "..."


def _hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode('utf-8')).hexdigest()


# ─── Pipeline State ───
pipeline_state = {
    "stage": "idle",
    "progress": "",
    "collected": 0,
    "candidates": 0,
    "classified": 0,
    "matches": 0,
    "total_groups": 0,
    "current_group": 0,
}

def get_scan_limit() -> int:
    try:
        db = SessionLocal()
        s = db.query(SystemSettings).first()
        db.close()
        if s:
            return s.scan_limit
    except Exception:
        pass
    return 2000


# ═══════════════════════════════════════════════════════════
# STAGE 1: COLLECT
# ═══════════════════════════════════════════════════════════
async def collect_messages():
    global pipeline_state
    pipeline_state["stage"] = "collecting"
    pipeline_state["collected"] = 0
    limit = get_scan_limit()

    log("[STAGE 1] Getting ALL dialogs...")
    dialogs = await client.get_dialogs(limit=None)
    groups = [d for d in dialogs if d.is_group or d.is_channel]
    pipeline_state["total_groups"] = len(groups)
    log(f"[STAGE 1] Found {len(dialogs)} total dialogs, {len(groups)} are groups/channels")

    log(f"\n{'='*60}")
    log(f"[STAGE 1] Collecting from {len(groups)} groups ({limit}/group)")
    log(f"{'='*60}")

    for i, dialog in enumerate(groups):
        name = dialog.name or "Unknown"
        pipeline_state["current_group"] = i + 1
        pipeline_state["progress"] = f"Collecting from {name}..."
        log(f"\n[{i+1}/{len(groups)}] 📥 {name}")

        count = 0
        try:
            batch = []
            async for msg in client.iter_messages(dialog, limit=limit):
                if msg.text and len(msg.text.strip()) >= 15:
                    batch.append(msg)

            log(f"  📨 Downloaded {len(batch)} messages, saving...")

            db = SessionLocal()
            try:
                # IMPORTANT: Since we wipe DB at start, we only need to deduplicate within THIS run.
                # However, for live running we DO need to check the DB. 
                # Let's dynamically get existing *right now* to avoid stale sets
                existing = set(r[0] for r in db.query(RawMessage.message_hash).all())
                for msg in batch:
                    h = _hash(msg.text)
                    if h not in existing:
                        db.add(RawMessage(
                            text=msg.text, group_name=name,
                            message_date=msg.date, message_hash=h,
                        ))
                        existing.add(h)
                        count += 1
                db.commit()
            finally:
                db.close()
        except Exception as e:
            log(f"  ❌ Error: {e}")
            import traceback; traceback.print_exc()

        pipeline_state["collected"] += count
        log(f"  → {count} new messages saved")

    log(f"\n✅ Stage 1 complete: {pipeline_state['collected']} messages collected")


# ═══════════════════════════════════════════════════════════
# STAGE 2: SCORE & CLASSIFY
# ═══════════════════════════════════════════════════════════
async def score_and_classify():
    """Score all unprocessed messages locally. INSTANT."""
    global pipeline_state
    pipeline_state["stage"] = "scoring"

    db = SessionLocal()
    unprocessed = db.query(RawMessage).filter(RawMessage.is_processed == False).all()

    log(f"\n{'='*60}")
    log(f"[STAGE 2] Scoring {len(unprocessed)} messages locally")
    log(f"{'='*60}")

    matches = 0
    existing_hashes = set(r[0] for r in db.query(JobPost.message_hash).all())

    for msg in unprocessed:
        result = score_message(msg.text)

        if result["is_job"] and msg.message_hash not in existing_hashes:
            db.add(JobPost(
                tier=result["tier"],
                title=result["title"],
                summary=f"Matched: {', '.join(result['skills'][:5]) if result['skills'] else 'General job post'}",
                original_text=msg.text,
                source_group=msg.group_name,
                message_date=msg.message_date,
                message_hash=msg.message_hash,
                matched_skills=",".join(result["skills"][:8]),
                industry=result.get("industry", ""),
                city=result.get("city", ""),
            ))
            existing_hashes.add(msg.message_hash)
            matches += 1

            if matches <= 20:
                log(f"  ✅ T{result['tier']} [{result['score']}pts] {result['title'][:50]} | {msg.group_name}")

        msg.is_candidate = result["is_job"]
        msg.is_processed = True

    db.commit()
    db.close()

    pipeline_state["matches"] = matches
    pipeline_state["candidates"] = matches
    log(f"\n✅ Stage 2 complete: {matches} job posts found!")


# ═══════════════════════════════════════════════════════════
# FULL PIPELINE
# ═══════════════════════════════════════════════════════════
async def run_pipeline():
    global pipeline_state
    if pipeline_state["stage"] not in ("idle", "complete"):
        log("[PIPELINE] Already running, skipping.")
        return

    log("[PIPELINE] 🚀 Starting pipeline...")
    pipeline_state["stage"] = "starting"
    pipeline_state["collected"] = 0
    pipeline_state["candidates"] = 0
    pipeline_state["classified"] = 0
    pipeline_state["matches"] = 0

    try:
        log("[PIPELINE] 🧹 Clearing previous data for a fresh run...")
        db = SessionLocal()
        try:
            db.query(JobPost).delete()
            db.query(RawMessage).delete()
            db.commit()
        finally:
            db.close()
            
        await collect_messages()
        await score_and_classify()
    except Exception as e:
        log(f"[PIPELINE] ❌ Fatal error: {e}")
        import traceback; traceback.print_exc()
    finally:
        pipeline_state["stage"] = "complete"
        pipeline_state["progress"] = "Done"
        log(f"\n{'='*60}")
        log(f"[PIPELINE] ✅ COMPLETE")
        log(f"  📥 Collected: {pipeline_state['collected']} messages")
        log(f"  🎯 Matches: {pipeline_state['matches']} jobs found")
        log(f"{'='*60}")





# ═══════════════════════════════════════════════════════════
# LIVE LISTENER
# ═══════════════════════════════════════════════════════════
@client.on(events.NewMessage)
async def on_new_message(event):
    if not (event.is_group or event.is_channel):
        return
    text = event.raw_text
    if not text or len(text.strip()) < 15:
        return

    group_name = "Unknown"
    try:
        chat = await event.get_chat()
        group_name = getattr(chat, 'title', 'Unknown')
    except Exception:
        pass

    h = _hash(text)
    db = SessionLocal()
    exists = db.query(RawMessage).filter(RawMessage.message_hash == h).first()
    if not exists:
        result = score_message(text)
        raw = RawMessage(
            text=text, group_name=group_name,
            message_date=event.date, message_hash=h,
            is_candidate=result["is_job"], is_processed=True,
        )
        db.add(raw)

        if result["is_job"]:
            existing_job = db.query(JobPost).filter(JobPost.message_hash == h).first()
            if not existing_job:
                db.add(JobPost(
                    tier=result["tier"], title=result["title"],
                    summary=f"Matched: {', '.join(result['skills'][:5]) if result['skills'] else 'General'}",
                    original_text=text, source_group=group_name,
                    message_date=event.date, message_hash=h,
                    matched_skills=",".join(result["skills"][:8]),
                    industry=result.get("industry", ""),
                    city=result.get("city", ""),
                ))
                log(f"[LIVE] ✅ T{result['tier']} | {result['title'][:50]} | {group_name}")

        db.commit()
    db.close()


async def run_bot():
    log("[BOT] Starting Telegram client...")
    await client.start(phone=PHONE_NUMBER)
    me = await client.get_me()
    log(f"[BOT] ✅ Signed in as {me.first_name} {me.last_name or ''}")
    log("[BOT] Listening for new messages in all groups/channels...")


if __name__ == '__main__':
    asyncio.run(run_bot())
