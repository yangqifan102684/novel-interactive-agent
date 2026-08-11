"""时间推演工具：计算剧情时间流逝，匹配原著时间节点。"""
from __future__ import annotations

# 原著时间节点锚点（示例，实际从 data/novels 抽取）
ANCHORS: dict[str, int] = {
    "开篇": 0,
    "大闹天宫": 100,
    "取经启程": 200,
}


def elapsed_days(start_node: str, end_node: str) -> int:
    """返回两个时间节点之间的相对天数（占位线性映射）。"""
    start = ANCHORS.get(start_node, 0)
    end = ANCHORS.get(end_node, 0)
    return abs(end - start)


def match_node(label: str) -> str | None:
    """将自由文本匹配到最近的原著时间节点。"""
    return label if label in ANCHORS else None
