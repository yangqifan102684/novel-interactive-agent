"""地理行程工具：计算古代地点间行程时间与路线合理性。"""
from __future__ import annotations

# 示例邻接距离（单位：日），实际从原著地理知识库加载
_DISTANCE: dict[tuple[str, str], int] = {
    ("长安", "洛阳"): 3,
}


def travel_days(origin: str, destination: str) -> int:
    """返回两地间行程天数；未知路线返回 -1。"""
    if origin == destination:
        return 0
    return _DISTANCE.get((origin, destination), _DISTANCE.get((destination, origin), -1))


def is_reachable(origin: str, destination: str) -> bool:
    """判断两地之间是否存在可行路线。"""
    return travel_days(origin, destination) >= 0
