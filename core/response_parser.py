"""模型输出结构化解析：将自由文本 / 模拟输出中的标记段落抽取为结构化字段。

无论是真实模型还是 Mock 模式，统一约定以下标记段落：

- 剧情编排：``【叙事】`` ``【选项】`` ``【分支】`` ``【状态变更】``
- 角色演绎：``【对白】`` ``【行动】`` ``【心理】``

解析失败时回退到合理默认值，保证流程不中断。
"""
from __future__ import annotations

import json
import re
from typing import Any

from app.schemas.state_change import BranchLevel

_SECTION_RE = re.compile(r"【(.+?)】")


def section(text: str, start: str, end: str | None = None) -> str:
    """提取 ``start`` 与 ``end`` 标记之间的文本（不含标记本身）。"""
    s = text.find(start)
    if s == -1:
        return ""
    s += len(start)
    if end is None:
        return text[s:].strip()
    e = text.find(end, s)
    return (text[s:e] if e != -1 else text[s:]).strip()


def parse_options(block: str) -> list[str]:
    """从选项段落解析出选项列表，兼容「1. xxx / 1、xxx / 纯文本」多种写法。"""
    opts: list[str] = []
    for line in block.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^\d+[\.、]\s*(.+)$", line)
        if m:
            opts.append(m.group(1).strip())
        elif not opts:  # 无编号兜底：整行作为单个选项
            opts.append(line)
    return opts


def safe_json(block: str, default: Any) -> Any:
    """容错解析 JSON，支持 ```json 代码块包裹与纯对象抽取。"""
    block = block.strip()
    if not block:
        return default
    try:
        return json.loads(block)
    except (json.JSONDecodeError, ValueError):
        m = re.search(r"\{.*\}", block, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except (json.JSONDecodeError, ValueError):
                return default
        return default


def parse_plot(text: str) -> dict[str, Any]:
    """解析剧情编排输出 → 叙事 / 选项 / 分支等级 / 状态变更。"""
    story_text = section(text, "【叙事】", "【选项】") or text.strip()
    options = parse_options(section(text, "【选项】", "【分支】")) or [
        "继续观察四周",
        "与身边人交谈",
        "依原计划行动",
    ]
    branch_raw = (section(text, "【分支】", "【状态变更】") or "micro").strip()
    branch = branch_raw if branch_raw in BranchLevel._value2member_map_ else BranchLevel.MICRO
    state_changes = safe_json(section(text, "【状态变更】", None), {})
    return {
        "story_text": story_text,
        "options": options,
        "branch_level": branch,
        "state_changes": state_changes or {},
    }


def parse_character(text: str) -> dict[str, str]:
    """解析角色演绎输出 → 对白 / 行动 / 心理活动。"""
    return {
        "dialogue": section(text, "【对白】", "【行动】") or text.strip(),
        "action": section(text, "【行动】", "【心理】") or "",
        "internal_thought": section(text, "【心理】", None) or "",
    }
