"""规则判定工具：战力对比、事件触发条件等规则化逻辑（避免模型自由计算出错）。"""
from __future__ import annotations


def compare_power(a: int, b: int) -> str:
    """战力对比，返回 'win' / 'lose' / 'tie'。"""
    if a > b:
        return "win"
    if a < b:
        return "lose"
    return "tie"


def event_triggered(required_flags: dict[str, bool], current: dict[str, bool]) -> bool:
    """判断事件触发条件是否满足（所有必需标记为真）。"""
    return all(current.get(k, False) == v for k, v in required_flags.items())
