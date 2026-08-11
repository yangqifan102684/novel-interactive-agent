"""角色演绎 Agent（CharacterAgent）：单角色视角演绎单元，严格遵循人设与认知边界。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger

from app.schemas.character import CharacterProfile
from app.schemas.world_state import WorldState
from core.model_dispatcher import ModelDispatcher
from core.prompt_hub import PromptHub
from core.response_parser import parse_character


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
        self.profile = profile or self._load_profile(character_id)
        self.dispatcher = dispatcher
        self.prompts = prompts

    @staticmethod
    def _load_profile(character_id: str) -> CharacterProfile:
        """尝试从 data/characters/{id}.json 加载种子人设；缺失时回退到默认空人设。"""
        path = Path("data") / "characters" / f"{character_id}.json"
        if path.exists():
            try:
                return CharacterProfile.model_validate_json(path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"角色 {character_id} 人设加载失败，使用默认人设: {exc}")
        return CharacterProfile(character_id=character_id, name=character_id)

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
        parsed = parse_character(text)
        logger.debug(f"角色 {self.character_id} 生成行动提案（结构化解析）")
        return CharacterActionProposal(
            character_id=self.character_id,
            dialogue=parsed["dialogue"],
            action=parsed["action"],
            internal_thought=parsed["internal_thought"],
        )
