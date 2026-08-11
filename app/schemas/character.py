"""角色人设数据结构。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class CharacterProfile(BaseModel):
    """角色结构化人设（认知边界由 known_events / forbidden_actions 约束）。"""

    character_id: str
    name: str
    identity: str = Field("", description="身份背景")
    personality: list[str] = Field(default_factory=list, description="性格标签")
    motivation: str = Field("", description="核心动机")
    speech_style: str = Field("", description="语体风格")
    relationships: dict[str, str] = Field(default_factory=dict, description="人物关系")
    known_events: list[str] = Field(default_factory=list, description="已知事件列表（认知边界）")
    forbidden_actions: list[str] = Field(default_factory=list, description="禁忌行为")
