"""世界状态与角色状态数据结构。"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CharacterState(BaseModel):
    """单个角色在世界线中的属性状态。"""

    character_id: str
    name: str
    location: str = ""
    mood: str = ""
    attributes: dict[str, Any] = Field(default_factory=dict)
    alive: bool = True
    notes: str = ""


class WorldState(BaseModel):
    """全局世界状态核心数据结构（唯一真值）。"""

    worldline_id: str
    timeline_node: str = Field(..., description="当前时间节点")
    location: str = Field("", description="当前地理位置")
    character_states: dict[str, CharacterState] = Field(default_factory=dict)
    relationships: dict[str, Any] = Field(default_factory=dict, description="人物关系矩阵")
    event_flags: dict[str, bool] = Field(default_factory=dict, description="事件触发标记")
    faction_status: dict[str, Any] = Field(default_factory=dict, description="势力状态")
    history_log: list[str] = Field(default_factory=list, description="已发生事件日志")
