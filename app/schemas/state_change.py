"""状态变更提案与分支等级定义。"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class BranchLevel(str, Enum):
    """分支等级。"""

    MICRO = "micro"  # 微分支：仅影响当前对话，无状态变更
    MEDIUM = "medium"  # 中分支：影响局部剧情与角色关系
    MAJOR = "major"  # 大分支：改变原著核心事件，触发世界线分叉


class StateChangeProposal(BaseModel):
    """角色/剧情 Agent 提交的状态变更提案，由总控裁决后原子写入。"""

    worldline_id: str
    branch_level: BranchLevel = BranchLevel.MICRO
    character_updates: dict[str, dict[str, Any]] = Field(default_factory=dict)
    relationship_updates: dict[str, Any] = Field(default_factory=dict)
    event_flags: dict[str, bool] = Field(default_factory=dict)
    faction_updates: dict[str, Any] = Field(default_factory=dict)
    history_events: list[str] = Field(default_factory=list)
    new_worldline: bool = Field(False, description="major 分支时为 True，触发世界线分叉")
    reason: str = Field("", description="变更理由说明")
