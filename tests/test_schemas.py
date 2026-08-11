"""脚手架冒烟测试：验证共享数据结构可正确构造与序列化。"""
from app.schemas.character import CharacterProfile
from app.schemas.request_response import ActionType, AgentResponse, UserRequest
from app.schemas.state_change import BranchLevel, StateChangeProposal
from app.schemas.world_state import WorldState


def test_user_request_and_response():
    req = UserRequest(
        user_id="u1",
        worldline_id="w1",
        character_id="c1",
        user_input="你好",
        action_type=ActionType.INTERACT,
    )
    assert req.action_type == ActionType.INTERACT
    resp = AgentResponse(code=0, message="ok")
    assert resp.code == 0


def test_world_state_and_character():
    ws = WorldState(worldline_id="w1", timeline_node="开篇")
    assert ws.timeline_node == "开篇"
    cp = CharacterProfile(character_id="c1", name="测试", personality=["勇猛"])
    assert cp.name == "测试"
    assert cp.personality[0] == "勇猛"


def test_state_change_proposal_branch():
    prop = StateChangeProposal(worldline_id="w1", branch_level=BranchLevel.MAJOR)
    assert prop.branch_level == BranchLevel.MAJOR
