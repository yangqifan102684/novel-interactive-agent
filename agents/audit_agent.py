"""合规审核 Agent（AuditAgent）：全链路内容安全与逻辑合规校验。"""
from __future__ import annotations

from dataclasses import dataclass

from loguru import logger

from app.schemas.state_change import StateChangeProposal
from core.model_dispatcher import ModelDispatcher
from core.prompt_hub import PromptHub

# 基础违规词表（规则兜底，生产环境接入专业内容安全服务）
_FORBIDDEN_WORDS = ["违反", "违规示例"]


@dataclass
class AuditResult:
    passed: bool
    reason: str = ""
    detail: str = ""


class AuditAgent:
    """输入校验、内容安全、人设一致性、世界观常识四重校验。"""

    def __init__(self, dispatcher: ModelDispatcher, prompts: PromptHub) -> None:
        self.dispatcher = dispatcher
        self.prompts = prompts

    def check_input(self, text: str) -> AuditResult:
        """检测用户输入的违规内容与恶意指令。"""
        if any(w in text for w in _FORBIDDEN_WORDS):
            return AuditResult(False, "输入含违规内容")
        # TODO: 调用模型做恶意指令 / 越权请求检测
        return AuditResult(True)

    def check_output(
        self, text: str, character_proposal, proposal: StateChangeProposal
    ) -> AuditResult:
        """内容安全、人设一致性、世界观常识三重校验。"""
        if any(w in text for w in _FORBIDDEN_WORDS):
            return AuditResult(False, "生成内容含敏感/违规内容")
        # TODO: 人设一致性校验（模型判定是否符合角色性格/身份/行为逻辑）
        # TODO: 世界观常识校验（是否违背古代常识/原著设定/时间线）
        logger.debug("内容三重校验通过（脚手架占位）")
        return AuditResult(True)
