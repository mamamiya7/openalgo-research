"""Durable options plans, immutable data snapshots and replay receipts."""

from __future__ import annotations

import threading

from sqlalchemy import JSON, Boolean, Float, ForeignKey, LargeBinary, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, deferred, mapped_column, sessionmaker

from database.engine_factory import create_db_engine

engine = create_db_engine()
session_factory = sessionmaker(bind=engine, expire_on_commit=False)
_schema_lock = threading.Lock()
_schema_ready = False


class Base(DeclarativeBase):
    pass


class OptionsSnapshot(Base):
    __tablename__ = "options_bt_snapshot"

    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[bytes] = deferred(mapped_column(LargeBinary))


class OptionsPlan(Base):
    __tablename__ = "options_bt_plan"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner: Mapped[str] = mapped_column(String(255), index=True)
    source: Mapped[str] = mapped_column(String(10))
    coverage_mode: Mapped[str] = mapped_column(String(10))
    start_date: Mapped[str] = mapped_column(String(10))
    end_date: Mapped[str] = mapped_column(String(10))
    coverage: Mapped[dict] = mapped_column(JSON)
    provider_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    digest: Mapped[str | None] = mapped_column(ForeignKey(OptionsSnapshot.digest))
    created_at: Mapped[float] = mapped_column(Float)


class OptionsRun(Base):
    __tablename__ = "options_bt_run"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner: Mapped[str] = mapped_column(String(255), index=True)
    plan_id: Mapped[str] = mapped_column(ForeignKey(OptionsPlan.id))
    name: Mapped[str] = mapped_column(String(120))
    script: Mapped[str] = deferred(mapped_column(Text))
    program: Mapped[str] = deferred(mapped_column(Text))
    settings: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12))
    stage: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(Text)
    progress: Mapped[dict] = mapped_column(JSON)
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result: Mapped[dict | None] = deferred(mapped_column(JSON, nullable=True))
    digest: Mapped[str | None] = mapped_column(ForeignKey(OptionsSnapshot.digest))
    created_at: Mapped[float] = mapped_column(Float)
    updated_at: Mapped[float] = mapped_column(Float)
    active_slot: Mapped[str | None] = mapped_column(String(10), unique=True)
    worker_token: Mapped[str | None] = mapped_column(String(32))
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)


def ensure_schema() -> None:
    global _schema_ready
    with _schema_lock:
        if not _schema_ready:
            Base.metadata.create_all(engine)
            _schema_ready = True
