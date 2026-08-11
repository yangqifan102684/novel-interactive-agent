"""接入层标准请求/响应数据结构。"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """操作类型。"""

    INTERACT = "interact"
    CREATE_WORLDLINE = "create_worldline"
    SWITCH_CHARACTER = "switch_character"
    SAVE = "save"
    LOAD = "load"


class UserRequest(BaseModel):
    """总控调度 Agent 的标准化输入。"""

    user_id: str = Field(..., description="用户唯一标识")
    worldline_id: str = Field(..., description="世界线ID")
    character_id: str = Field(..., description="当前扮演角色ID")
    user_input: str = Field(..., description="用户输入内容（选项值或自由文本）")
    action_type: ActionType = Field(..., description="操作类型")
    # 创建世界线时的附加字段
    novel_id: str | None = Field(None, description="原著作品ID（create_worldline 时使用）")
    timeline_node: str | None = Field(None, description="初始时间节点（create_worldline 时使用）")


class AgentResponse(BaseModel):
    """总控调度 Agent 的标准化输出。"""

    code: int = Field(..., description="状态码")
    message: str = Field(..., description="提示信息")
    story_text: str = Field("", description="剧情叙事文本")
    options: list[str] = Field(default_factory=list, description="交互选项列表")
    current_node: str = Field("", description="当前剧情节点标识")
    state_changes: dict[str, Any] = Field(default_factory=dict, description="本次状态变更摘要")
