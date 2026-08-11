"""全局状态管理器：世界状态的唯一读写入口，保证数据一致性与原子性。

脚手架阶段使用进程内内存存储，便于无外部依赖直接跑通主流程；
生产环境将 Redis 缓存 + PostgreSQL 持久化接入点标注于 TODO。
"""
from __future__ import annotations

import threading
from typing import Any

from loguru import logger

from app.schemas.state_change import StateChangeProposal
from app.schemas.world_state import CharacterState, WorldState


class WorldStateManager:
    """世界状态唯一读写入口（唯一真值原则）。"""

    def __init__(self) -> None:
        self._store: dict[str, WorldState] = {}
        self._snapshots: dict[str, WorldState] = {}
        self._change_log: dict[str, list[dict[str, Any]]] = {}
        self._lock = threading.Lock()
        # TODO: 接入 Redis 缓存与 PostgreSQL 持久化（db/session.py）

    # ---- 读写 ----
    def load(self, worldline_id: str) -> WorldState:
        with self._lock:
            if worldline_id not in self._store:
                raise KeyError(f"世界线不存在: {worldline_id}")
            return self._store[worldline_id]

    def save(self, state: WorldState) -> None:
        with self._lock:
            self._store[state.worldline_id] = state.model_copy(deep=True)

    # ---- 原子更新（仅总控调度 Agent 调用） ----
    def atomic_update(self, proposal: StateChangeProposal) -> WorldState:
        with self._lock:
            if proposal.worldline_id not in self._store:
                raise KeyError(f"世界线不存在: {proposal.worldline_id}")
            state = self._store[proposal.worldline_id].model_copy(deep=True)
            for cid, attrs in proposal.character_updates.items():
                if cid in state.character_states:
                    state.character_states[cid].attributes.update(attrs)
            state.relationships.update(proposal.relationship_updates)
            state.event_flags.update(proposal.event_flags)
            state.faction_status.update(proposal.faction_updates)
            state.history_log.extend(proposal.history_events)
            self._store[state.worldline_id] = state
            self._change_log.setdefault(state.worldline_id, []).append(
                {"reason": proposal.reason, "branch": proposal.branch_level.value}
            )
            logger.info(
                f"世界状态原子更新 worldline={state.worldline_id} branch={proposal.branch_level.value}"
            )
            return state

    # ---- 快照 / 回滚 / 分支复制 ----
    def snapshot(self, worldline_id: str, node: str) -> str:
        with self._lock:
            snap_id = f"{worldline_id}@{node}"
            self._snapshots[snap_id] = self._store[worldline_id].model_copy(deep=True)
            return snap_id

    def rollback(self, snapshot_id: str) -> WorldState:
        with self._lock:
            if snapshot_id not in self._snapshots:
                raise KeyError(f"快照不存在: {snapshot_id}")
            snap = self._snapshots[snapshot_id]
            self._store[snap.worldline_id] = snap.model_copy(deep=True)
            return snap

    # ---- 时间节点初始化 ----
    def init_from_anchor(
        self, worldline_id: str, novel_id: str, character_id: str, timeline_node: str
    ) -> WorldState:
        """根据原著时间锚点生成初始世界状态。

        TODO: 从 data/characters 与 data/novels 加载初始人设与关系矩阵。
        """
        state = WorldState(
            worldline_id=worldline_id,
            timeline_node=timeline_node,
            history_log=[
                f"世界线 {worldline_id} 于节点 {timeline_node} 开启（作品 {novel_id}）"
            ],
        )
        state.character_states[character_id] = CharacterState(
            character_id=character_id, name=character_id
        )
        self.save(state)
        return state

    def change_log(self, worldline_id: str) -> list[dict[str, Any]]:
        return self._change_log.get(worldline_id, [])
