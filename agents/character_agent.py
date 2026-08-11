"""角色演绎 Agent（CharacterAgent）：单角色视角演绎单元，严格遵循人设与认知边界。"""
from __future__ import annotations

from typing import Any

from loguru import logger

from app.schemas.character import CharacterProfile
from app.schemas.world_state import WorldState
from core.model_dispatcher import ModelDispatcher
from core.prompt_hub import PromptHub


class CharacterActionProposal:
    """角色行动/对白提案（由总控裁决后生效）。"""

    def __init__(
        self,
        character_id: str,
        dialogue: str = "",
        action: str = "",
        internal_thought: str = "",
        request_change: dict[str, Any] | None = None,
    ) -> None:
        self.character_id = character_id
        self.dialogue = dialogue
        self.action = action
        self.internal_thought = internal_thought
        self.request_change = request_change or {}


class CharacterAgent:
    """单角色视角演绎单元，支持多实例并行，人设与记忆完全隔离。"""

    def __init__(
        self,
        character_id: str,
        profile: CharacterProfile | None,
        dispatcher: ModelDispatcher,
        prompts: PromptHub,
    ) -> None:
        self.character_id = character_id
        self.profile = profile or CharacterProfile(character_id=character_id, name=character_id)
        self.dispatcher = dispatcher
        self.prompts = prompts

    def generate_action(
        self, user_input: str, world_state: WorldState, memory: list[str]
    ) -> CharacterActionProposal:
        """基于人设与认知边界生成角色行动提案（视角隔离：仅使用已知信息）。"""
        system = self.prompts.render(
            "character",
            name=self.profile.name,
            identity=self.profile.identity,
            personality="、".join(self.profile.personality),
            speech_style=self.profile.speech_style,
            motivation=self.profile.motivation,
            known_events="；".join(self.profile.known_events),
            forbidden="；".join(self.profile.forbidden_actions),
        )
        prompt = (
            f"当前节点：{world_state.timeline_node}，地点：{world_state.location}\n"
            f"用户（{self.profile.name}视角）输入：{user_input}\n"
            f"近期记忆：{memory[-5:]}\n"
            "请仅以本角色认知范围生成对白、行动与心理活动，禁止上帝视角。"
        )
        text = self.dispatcher.generate(prompt, system=system, task="core")
        # TODO: 解析模型输出为结构化 proposal（当前占位返回整段文本）
        logger.debug(f"角色 {self.character_id} 生成行动提案")
        return CharacterActionProposal(
            character_id=self.character_id,
            dialogue=text,
            action="",
            internal_thought="",
        )
