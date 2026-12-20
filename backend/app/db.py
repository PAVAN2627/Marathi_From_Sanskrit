"""Neon PostgreSQL database connection and SQLAlchemy 2.0 models (with JSONB trace logs)."""
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, sessionmaker

_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_ENV_PATH)

DATABASE_URL: Optional[str] = os.getenv("DATABASE_URL")


class Base(DeclarativeBase):
    pass


class CognateRecord(Base):
    __tablename__ = "cognates"

    id = Column(String(32), primary_key=True)
    sanskrit = Column(String(128), nullable=False, index=True)
    prakrit = Column(String(128), nullable=False)
    apabhramsha = Column(String(128), nullable=False)
    old_marathi = Column(String(128), nullable=False)
    modern_marathi = Column(String(128), nullable=False, index=True)
    ipa = Column(String(128), nullable=False)
    meaning = Column(Text, nullable=False)
    stratum = Column(String(64), nullable=False, index=True)
    source = Column(String(128), nullable=False)
    validation = Column(String(32), nullable=False)


class ReconstructionLog(Base):
    __tablename__ = "reconstruction_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    input_word = Column(String(128), nullable=False, index=True)
    predicted_form = Column(String(128), nullable=False)
    provenance = Column(String(32), nullable=False)
    trace_json = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


engine = create_engine(DATABASE_URL, pool_pre_ping=True) if DATABASE_URL else None
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False) if engine else None


def init_db() -> None:
    if engine is not None:
        Base.metadata.create_all(bind=engine)
