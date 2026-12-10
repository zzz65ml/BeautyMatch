from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import JSON, DateTime, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class FacialAnalysisRecord(Base):
    __tablename__ = "facial_analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_session_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    profile_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    corrections_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)


def create_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./beautymatch.sqlite3")
    if url.startswith("sqlite:///") and ":memory:" not in url:
        db_path = Path(url.removeprefix("sqlite:///"))
        db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
        poolclass=StaticPool if url.endswith(":memory:") else None,
        pool_pre_ping=True,
    )
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    return create_session_factory(database_url)


def dispose_session_factory(factory: sessionmaker[Session]) -> None:
    bind = factory.kw.get("bind")
    if isinstance(bind, Engine):
        bind.dispose()
