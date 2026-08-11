"""剧情编排 Agent（PlotAgent）：叙事逻辑核心，负责剧情生成、分支判定、收束控制。"""
from __future__ import annotations

from typing import Any

from loguru import logger

from app.schemas.state_change import BranchLevel
from app.schemas.world_state import WorldState
from core.model_dispatcher import ModelDispatcher
from core.prompt_hub import PromptHub


class PlotResult:
    """剧情编排结果。"""

    def __init__(
        self,
        story_text: str,
        options: list[str],
        state_changes: dict[str, Any],
        branch_level: BranchLevel,
        reason: str = "",
    ) -> None:
        self.story_text = story_text
        self.options = options
        self.state_changes = state_changes
        self.branch_level = branch_level
        self.reason = reason


class PlotAgent:
    """叙事逻辑核心。"""

    def __init__(self, dispatcher: ModelDispatcher, prompts: PromptHub) -> None:
        self.dispatcher = dispatcher
        self.prompts = prompts

    def generate(
        self,
        world_state: WorldState,
        user_input: str,
        character_proposal: Any,
        rag_context: str,
    ) -> PlotResult:
        """生成剧情文本、交互选项、状态变更提案与分支等级。"""
        system = self.prompts.render(
            "plot", location=world_state.location, node=world_state.timeline_node
        )
        prompt = (
            f"{rag_context}\n"
            f"世界状态：{world_state.model_dump_json()}\n"
            f"角色提案：{getattr(character_proposal, 'dialogue', '')}\n"
            f"用户决策：{user_input}\n"
            "生成 2-3 个符合逻辑的轻量化交互选项，并判定分支等级（micro/medium/major）。"
        )
        text = self.dispatcher.generate(prompt, system=system, task="core")
        # TODO: 结构化解析（分支等级、状态变更提案）
        return PlotResult(
            story_text=text,
            options=["继续观察四周", "与身边人交谈", "依原计划行动"],
            state_changes={},
            branch_level=BranchLevel.MICRO,
            reason="脚手架占位：未接入结构化解析",
        )

    def regenerate(self, prev: PlotResult, reason: str, rag_context: str) -> PlotResult:
        """内容校验未通过时，根据修正方向重生成。"""
        logger.warning(f"剧情重生成，修正方向：{reason}")
        return self.generate(
            WorldState(worldline_id="", timeline_node=prev.branch_level.value),
            user_input=f"（根据修正意见重生成：{reason}）",
            character_proposal=prev,
            rag_context=rag_context,
        )

    def generate_opening(self, world_state: WorldState, character_id: str) -> PlotResult:
        """生成新世界线的开场叙事与初始交互选项。"""
        prompt = (
            f"世界线 {world_state.worldline_id} 于节点 {world_state.timeline_node} 开启，"
            f"扮演角色 {character_id}。生成一段开场叙事与初始交互选项。"
        )
        text = self.dispatcher.generate(prompt, system=self.prompts.render("plot"), task="core")
        return PlotResult(
            story_text=text,
            options=["接受使命", "暂作观望", "另寻出路"],
            state_changes={},
            branch_level=BranchLevel.MICRO,
        )
