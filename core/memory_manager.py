"""记忆管理模块：分层记忆，解决长剧情遗忘与人设漂移问题。

分层：短期（会话上下文）/ 中期（向量库语义召回）/ 长期（固定注入 Prompt）。
脚手架阶段使用进程内存储；中期记忆向量化接入点标注于 TODO。
"""
from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass
class _MemoryItem:
    text: str
    importance: int = 1


class MemoryManager:
    """按角色×世界线维度管理剧情记忆。"""

    def __init__(self) -> None:
        self._short: dict[tuple[str, str], list[str]] = {}
        self._mid: dict[tuple[str, str], list[_MemoryItem]] = {}
        self._lock = threading.Lock()
        # TODO: 中期记忆写入向量库（Milvus / pgvector），按语义相似度召回

    def write_memory(
        self, character_id: str, worldline_id: str, content: str, importance: int = 1
    ) -> None:
        """按角色与世界线维度持久化存储剧情记忆。"""
        key = (character_id, worldline_id)
        with self._lock:
            self._mid.setdefault(key, []).append(_MemoryItem(content, importance))
            short = self._short.setdefault(key, [])
            short.append(content)
            if len(short) > 20:  # 短期记忆滑动窗口
                short.pop(0)

    def recall(
        self, character_id: str, worldline_id: str, context: str = "", top_k: int = 5
    ) -> list[str]:
        """根据当前场景上下文，语义召回相关历史记忆。"""
        key = (character_id, worldline_id)
        with self._lock:
            items = sorted(self._mid.get(key, []), key=lambda x: x.importance, reverse=True)
            return [it.text for it in items[:top_k]]

    def summarize(self, character_id: str, worldline_id: str) -> str:
        """对长周期记忆做摘要压缩（占位）。"""
        key = (character_id, worldline_id)
        items = self._mid.get(key, [])
        return "；".join(it.text for it in items[-10:])
