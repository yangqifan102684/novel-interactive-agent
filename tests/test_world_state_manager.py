"""脚手架冒烟测试：验证全局状态管理器的原子更新与快照能力。"""
from app.schemas.state_change import BranchLevel, StateChangeProposal
from app.schemas.world_state import WorldState
from core.world_state_manager import WorldStateManager


def test_atomic_update_and_snapshot():
    mgr = WorldStateManager()
    state = mgr.init_from_anchor("wl1", "xyj", "sun_wukong", "大闹天宫")
    assert isinstance(state, WorldState)

    prop = StateChangeProposal(
        worldline_id="wl1",
        branch_level=BranchLevel.MEDIUM,
        character_updates={"sun_wukong": {"hp": 80}},
        history_events=["悟空大闹天宫"],
    )
    updated = mgr.atomic_update(prop)
    assert updated.character_states["sun_wukong"].attributes.get("hp") == 80
    assert "悟空大闹天宫" in updated.history_log

    snap_id = mgr.snapshot("wl1", "大闹天宫")
    assert mgr.rollback(snap_id).worldline_id == "wl1"

    assert len(mgr.change_log("wl1")) == 1
