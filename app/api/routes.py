"""API 路由：请求校验、路由分发到总控调度 Agent。"""
from __future__ import annotations

from fastapi import APIRouter

from agents.master_agent import MasterAgent
from app.schemas.request_response import ActionType, AgentResponse, UserRequest

router = APIRouter()
_master = MasterAgent()


@router.post("/interact", response_model=AgentResponse)
async def interact(req: UserRequest) -> AgentResponse:
    """统一交互入口，按 action_type 路由到对应业务流程（interact/save/load/switch_character）。"""
    return await _master.process(req)


@router.post("/worldline", response_model=AgentResponse)
async def create_worldline(req: UserRequest) -> AgentResponse:
    """创建新世界线（角色+时间节点开局）。"""
    req.action_type = ActionType.CREATE_WORLDLINE
    return await _master.process(req)
