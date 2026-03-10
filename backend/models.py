from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from backend.database import Base
import datetime

class RawMessage(Base):
    """Every message downloaded from Telegram."""
    __tablename__ = "raw_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    text = Column(Text)
    group_name = Column(String, index=True)
    message_date = Column(DateTime, index=True)
    message_hash = Column(String, unique=True, index=True)
    is_candidate = Column(Boolean, default=False, index=True)
    is_processed = Column(Boolean, default=False, index=True)

class JobPost(Base):
    """Scored job posts."""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tier = Column(Integer, index=True)
    title = Column(String, index=True)
    summary = Column(Text)
    original_text = Column(Text)
    source_group = Column(String, default="Unknown")
    message_date = Column(DateTime, index=True)
    message_hash = Column(String, unique=True, index=True)
    matched_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default="New")
    # New: extracted metadata for filtering
    matched_skills = Column(Text, default="")  # comma-separated skills matched
    industry = Column(String, default="")       # auto-detected industry
    city = Column(String, default="")           # auto-detected city/location

class SystemSettings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True)
    system_prompt = Column(Text)
    scan_limit = Column(Integer, default=2000)
    s_tier_keywords = Column(Text, default="")  # JSON array of S-tier role patterns
    a_tier_keywords = Column(Text, default="")  # JSON array of A-tier role patterns
    job_keywords = Column(Text, default="")     # JSON array of job detection keywords
