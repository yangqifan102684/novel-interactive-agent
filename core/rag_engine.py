"""RAG 检索引擎：原著事实底座，为生成类 Agent 提供事实依据，降低幻觉。

脚手架阶段使用本地关键词检索占位；生产环境接入 Milvus 向量库（TODO）。
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from loguru import logger

from config import settings
from core import mock_data

_DATA_DIR = Path("data")
_LOCAL_INDEX: dict[str, str] = {}
_lock = threading.Lock()


class RAGEngine:
    """原著事实检索与结果注入。"""

    def __init__(self) -> None:
        self._top_k = settings.vec.top_k
        if settings.app.mock:
            # Mock 模式：注入内置四大名著语料，无需 Milvus / 原始文件
            with _lock:
                _LOCAL_INDEX.update(mock_data.MOCK_CORPUS)
        # TODO: 初始化 Milvus 客户端（settings.db.milvus_*）

    def retrieve_scene(self, timeline_node: str) -> list[str]:
        """根据当前剧情节点召回对应原著原文片段。"""
        return self._keyword_search(f"scene:{timeline_node}")

    def retrieve_character(self, character_id: str) -> str:
        """召回指定角色的原著设定与关键经历。"""
        if settings.app.mock and character_id in mock_data.MOCK_CHARACTERS:
            return json.dumps(mock_data.MOCK_CHARACTERS[character_id], ensure_ascii=False)
        path = _DATA_DIR / "characters" / f"{character_id}.json"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return _LOCAL_INDEX.get(f"char:{character_id}", "")

    def retrieve_world_knowledge(self, query: str) -> list[str]:
        """召回官职、地理、礼仪、器物等常识信息。"""
        return self._keyword_search(f"kg:{query}")

    def query_kg(self, entity: str) -> dict[str, Any]:
        """查询人物关系、事件因果关联。"""
        # TODO: 对接知识图谱
        return {"entity": entity, "relations": []}

    def inject(self, results: list[str]) -> str:
        """将检索结果格式化为 Prompt 片段。"""
        if not results:
            return ""
        return "\n\n【原著事实参考】\n" + "\n".join(f"- {r}" for r in results[: self._top_k])

    @staticmethod
    def _keyword_search(key: str) -> list[str]:
        with _lock:
            hits = [v for k, v in _LOCAL_INDEX.items() if key in k]
        logger.debug(f"RAG 关键词检索 key={key} hits={len(hits)}")
        return hits[: settings.vec.top_k]
