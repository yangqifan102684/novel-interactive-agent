"""ORM 模型定义。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    user_id = Column(String(64), primary_key=True)
    nickname = Column(String(128), default="")
    created_at = Column(DateTime, default=_now)
    worldlines = relationship("Worldline", back_populates="owner")


class Worldline(Base):
    __tablename__ = "worldlines"
    worldline_id = Column(String(64), primary_key=True)
    user_id = Column(String(64), ForeignKey("users.user_id"))
    novel_id = Column(String(64), default="")
    character_id = Column(String(64), default="")
    created_at = Column(DateTime, default=_now)
    owner = relationship("User", back_populates="worldlines")


class WorldStateSnapshot(Base):
    __tablename__ = "world_state_snapshots"
    id = Column(Integer, primary_key=True, autoincrement=True)
    worldline_id = Column(String(64), index=True)
    timeline_node = Column(String(64))
    state_json = Column(JSON)
    created_at = Column(DateTime, default=_now)


class Memory(Base):
    __tablename__ = "memories"
    id = Column(Integer, primary_key=True, autoincrement=True)
    character_id = Column(String(64), index=True)
    worldline_id = Column(String(64), index=True)
    content = Column(Text)
    importance = Column(Integer, default=1)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String(32), index=True)
    stage = Column(String(32))
    passed = Column(Integer, default=1)
    detail = Column(Text)


class ChangeLog(Base):
    __tablename__ = "change_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    worldline_id = Column(String(64), index=True)
    branch = Column(String(16))
    reason = Column(Text)
