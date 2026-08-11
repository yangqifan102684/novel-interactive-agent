"""用户管理 Agent（UserAgent）：用户数据、存档、偏好的统一管理者。"""
from __future__ import annotations

import threading
from typing import Any

from loguru import logger


class UserAgent:
    """用户与世界线存档管理（脚手架用内存存储，TODO 接入 PostgreSQL）。"""

    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._worldlines: dict[str, list[str]] = {}  # user_id -> [worldline_id]
        self._saved: set[str] = set()
        self._lock = threading.Lock()

    def create_worldline(self, user_id: str, novel_id: str, worldline_id: str | None = None) -> str:
        """创建用户世界线存档记录，返回世界线ID。

        worldline_id 由调用方（总控）传入并作为权威标识；未传入时自动生成。
        """
        wl_id = worldline_id or f"wl_{user_id[-4:]}_{novel_id}_{id(self)}"
        with self._lock:
            self._users.setdefault(user_id, {})
            self._worldlines.setdefault(user_id, []).append(wl_id)
        logger.info(f"创建世界线 {wl_id} (user={user_id}, novel={novel_id})")
        return wl_id

    def fork_worldline(self, user_id: str, parent_wl: str) -> str:
        """平行世界线分叉（major 分支触发）。"""
        wl_id = f"wl_fork_{parent_wl}_{id(self)}"
        with self._lock:
            self._worldlines.setdefault(user_id, []).append(wl_id)
        logger.info(f"世界线分叉 {parent_wl} -> {wl_id}")
        return wl_id

    def save_worldline(self, user_id: str, worldline_id: str) -> None:
        """存档世界线。"""
        self._saved.add(worldline_id)
        logger.info(f"存档 worldline={worldline_id} user={user_id}")

    def load_worldline(self, user_id: str, worldline_id: str) -> bool:
        """读档世界线，返回是否成功。"""
        return worldline_id in self._saved

    def switch_character(self, user_id: str, worldline_id: str, character_id: str) -> bool:
        """切换当前扮演角色（TODO: 更新并加载其记忆视图）。"""
        # TODO: 写入当前角色并切换记忆视图
        return True

    def list_worldlines(self, user_id: str) -> list[str]:
        """列出用户全部世界线。"""
        return self._worldlines.get(user_id, [])
