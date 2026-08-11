"""总控调度 Agent（MasterAgent）：系统唯一调度中枢与全局状态唯一写入裁决方。

核心定位：全链路流程总指挥，全局状态的唯一写入裁决方（唯一真值原则）。
所有 Agent 均为独立模块，通过标准化输入输出接口与总控交互，禁止跨 Agent 直接调用。
"""
from __future__ import annotations

import uuid
from typing import Any

from loguru import logger

from agents.audit_agent import AuditAgent, AuditResult
from agents.character_agent import CharacterActionProposal, CharacterAgent
from agents.plot_agent import PlotAgent, PlotResult
from agents.user_agent import UserAgent
from app.schemas.request_response import ActionType, AgentResponse, UserRequest
from app.schemas.state_change import StateChangeProposal
from config import settings
from core.memory_manager import MemoryManager
from core.model_dispatcher import ModelDispatcher
from core.prompt_hub import PromptHub
from core.rag_engine import RAGEngine
from core.world_state_manager import WorldStateManager
from utils.logger import get_logger


class MasterAgent:
    """全链路流程总指挥。"""

    def __init__(self) -> None:
        self.dispatcher = ModelDispatcher()
        self.state_mgr = WorldStateManager()
        self.rag = RAGEngine()
        self.memory = MemoryManager()
        self.prompts = PromptHub()
        self.audit = AuditAgent(self.dispatcher, self.prompts)
        self.plot = PlotAgent(self.dispatcher, self.prompts)
        self.user = UserAgent()
        self._char_pool: dict[str, CharacterAgent] = {}

    def _char_agent(self, character_id: str, profile=None) -> CharacterAgent:
        if character_id not in self._char_pool:
            self._char_pool[character_id] = CharacterAgent(
                character_id, profile, self.dispatcher, self.prompts
            )
        return self._char_pool[character_id]

    # ---- 统一入口 ----
    async def process(self, req: UserRequest) -> AgentResponse:
        rid = uuid.uuid4().hex[:8]
        log = get_logger(rid)
        log.info(
            f"请求进入 action={req.action_type.value} user={req.user_id} wl={req.worldline_id}"
        )
        try:
            if req.action_type == ActionType.CREATE_WORLDLINE:
                return await self._create_worldline(req, log)
            if req.action_type == ActionType.SAVE:
                return self._save(req)
            if req.action_type == ActionType.LOAD:
                return self._load(req)
            if req.action_type == ActionType.SWITCH_CHARACTER:
                return await self._switch_character(req)
            return await self._interact(req, log)
        except Exception as exc:  # noqa: BLE001
            log.exception(f"全链路异常: {exc}")
            return AgentResponse(code=500, message=f"服务异常: {exc}")

    # ---- 流程1：单轮用户交互主流程（核心链路） ----
    async def _interact(self, req: UserRequest, log) -> AgentResponse:
        # 2. 输入合规审核
        audit_in: AuditResult = self.audit.check_input(req.user_input)
        if not audit_in.passed:
            return AgentResponse(code=400, message=f"输入违规: {audit_in.reason}")

        # 3. 加载当前世界线最新状态
        try:
            state = self.state_mgr.load(req.worldline_id)
        except KeyError:
            return AgentResponse(code=404, message="世界线不存在")

        # 4. 召回当前角色相关剧情记忆
        memory_ctx = self.memory.recall(req.character_id, req.worldline_id)

        # 5. RAG 召回当前场景原著原文与世界观常识
        rag_ctx = self.rag.inject(
            self.rag.retrieve_scene(state.timeline_node)
            + self.rag.retrieve_world_knowledge(req.user_input)
        )

        # 6. 角色演绎 Agent 生成行动/对白提案（视角隔离）
        char_agent = self._char_agent(req.character_id)
        char_prop: CharacterActionProposal = char_agent.generate_action(
            user_input=req.user_input, world_state=state, memory=memory_ctx
        )

        # 7. 剧情编排 Agent 生成文本、选项、状态变更提案、分支等级
        plot: PlotResult = self.plot.generate(
            world_state=state,
            user_input=req.user_input,
            character_proposal=char_prop,
            rag_context=rag_ctx,
        )

        # 8. 内容安全/人设/世界观三重校验（最多重试2次）
        proposal = StateChangeProposal(
            worldline_id=req.worldline_id,
            branch_level=plot.branch_level,
            character_updates=plot.state_changes.get("character_updates", {}),
            relationship_updates=plot.state_changes.get("relationship_updates", {}),
            event_flags=plot.state_changes.get("event_flags", {}),
            faction_updates=plot.state_changes.get("faction_updates", {}),
            history_events=plot.state_changes.get("history_events", []),
            reason=plot.reason,
        )
        for attempt in range(settings.app.max_retries + 1):
            audit_out = self.audit.check_output(plot.story_text, char_prop, proposal)
            if audit_out.passed:
                break
            log.warning(f"内容校验未通过(attempt={attempt}): {audit_out.reason}")
            plot = self.plot.regenerate(plot, audit_out.reason, rag_ctx)
        else:
            return AgentResponse(code=422, message="内容多次校验未通过，已降级拦截")

        # 9. 原子写入状态变更（唯一真值写入点）
        new_state = self.state_mgr.atomic_update(proposal)
        if proposal.branch_level.value == "major" and proposal.new_worldline:
            self.user.fork_worldline(req.user_id, req.worldline_id)
            log.info("触发世界线分叉")

        # 10. 写入本轮剧情记忆
        self.memory.write_memory(
            req.character_id, req.worldline_id, plot.story_text, importance=2
        )

        # 11. 组装响应
        return AgentResponse(
            code=0,
            message="ok",
            story_text=plot.story_text,
            options=plot.options,
            current_node=new_state.timeline_node,
            state_changes=plot.state_changes,
        )

    # ---- 流程2：新世界线创建 ----
    async def _create_worldline(self, req: UserRequest, log) -> AgentResponse:
        novel_id = req.novel_id or "default"
        # worldline_id 由客户端权威提供（契约必填），不再另行生成，保证后续交互 id 一致
        wl_id = req.worldline_id
        self.user.create_worldline(req.user_id, novel_id, wl_id)
        state = self.state_mgr.init_from_anchor(
            wl_id, novel_id, req.character_id, req.timeline_node or "开篇"
        )
        opening = self.plot.generate_opening(state, req.character_id)
        self.memory.write_memory(req.character_id, wl_id, opening.story_text, importance=3)
        return AgentResponse(
            code=0,
            message="世界线已创建",
            story_text=opening.story_text,
            options=opening.options,
            current_node=state.timeline_node,
        )

    # ---- 存档 / 读档 / 切换角色 ----
    def _save(self, req: UserRequest) -> AgentResponse:
        node = self.state_mgr.load(req.worldline_id).timeline_node
        self.state_mgr.snapshot(req.worldline_id, node)
        self.user.save_worldline(req.user_id, req.worldline_id)
        return AgentResponse(code=0, message="已存档")

    def _load(self, req: UserRequest) -> AgentResponse:
        ok = self.user.load_worldline(req.user_id, req.worldline_id)
        return AgentResponse(code=0 if ok else 404, message="已读档" if ok else "存档不存在")

    async def _switch_character(self, req: UserRequest) -> AgentResponse:
        mem = self.memory.recall(req.character_id, req.worldline_id)
        node = self.state_mgr.load(req.worldline_id).timeline_node
        return AgentResponse(
            code=0,
            message="已切换角色",
            current_node=node,
            state_changes={"memory_view": mem[:3]},
        )
