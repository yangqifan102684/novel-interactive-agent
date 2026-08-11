"""Mock 数据层：在不依赖任何外部服务（大模型 / 向量库 / 数据库）的前提下，

为整个多视角叙事流程提供确定性、可复现的模拟数据。仅当 ``APP_MOCK=true`` 时启用。

设计原则：

- 所有输出均为纯函数 + 简单启发式提取，无任何网络 / IO 依赖；
- 大模型被替换为“结构化模拟输出”（叙事 + 选项 + 分支 + 状态变更），
  格式与真实模型约定一致，便于后续无缝切换回真实模型；
- 向量检索被替换为内置四大名著语料的关键词命中；
- 数据库被替换为 SQLite 内存库（见 ``db/session.py``）。
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

# ---------------------------------------------------------------------------
# 1. 四大名著 mock 语料（供 RAG 检索，无需 Milvus / 原始文件）
# ---------------------------------------------------------------------------
MOCK_CORPUS: dict[str, str] = {
    "scene:开篇": "【开篇】花果山福地，水帘洞洞天。一块仙石受天真地秀，日精月华，遂有灵通之意，迸裂产一石猴。",
    "scene:大闹天宫": "【大闹天宫】悟空嫌弼马温官小，反下天庭，自封齐天大圣，搅乱蟠桃盛会，偷丹偷酒，十方无敌。",
    "scene:取经启程": "【取经启程】大唐贞观年间，三藏奉旨往西天取经，五行山下揭符救出悟空，收为大徒弟，赐名行者。",
    "scene:三打白骨精": "【三打白骨精】白骨夫人三度幻化，欲食唐僧之肉；悟空火眼金睛连打三回，却被误会滥杀，悲愤东归。",
    "kg:官职": "【官职常识】弼马温为御马监正堂管事，未入流品；齐天大圣乃有官无禄之虚衔，不隶天庭诸司。",
    "kg:地理": "【地理常识】东胜神洲傲来国花果山，西牛贺洲灵台方寸山，南赡部洲乃大唐长安所在。",
    "kg:礼仪": "【礼仪常识】古者揖让而升，尊长在前；师徒之礼，弟子执巾瓶、侍立左右，唯师命是从。",
    "kg:器物": "【器物常识】金箍棒原名天河定底神珍铁，重一万三千五百斤，可大可小，藏于耳内。",
    "char:wukong": "【孙悟空】号齐天大圣、孙行者。花果山石猴出身，通七十二变，识地利、辨妖邪，性烈而忠勇。",
}

# 角色种子人设（与 data/characters/wukong.json 对应；供 RAG 角色检索与角色 Agent 参考）
MOCK_CHARACTERS: dict[str, dict[str, Any]] = {
    "wukong": {
        "character_id": "wukong",
        "name": "孙悟空",
        "identity": "花果山美猴王 / 齐天大圣 / 取经路上大徒弟",
        "personality": ["桀骜", "机敏", "忠勇", "好胜"],
        "motivation": "护送唐僧西天取经修成正果，亦要挣脱一切束缚。",
        "speech_style": "爽利直率，常带俚语机锋，自称「俺老孙」。",
        "relationships": {"唐僧": "师徒", "猪八戒": "师弟", "玉帝": "旧怨"},
        "known_events": ["大闹天宫", "五行山下被压五百年", "拜唐僧为师"],
        "forbidden_actions": ["背叛师父", "临阵脱逃"],
    }
}

# 默认分支（mock 模式固定为微分支，保证叙事可控、不触发世界线分叉）
DEFAULT_BRANCH = "micro"

# 中文字符范围（用于角色名提取，规避全角括号歧义）
_CN = r"\u4e00-\u9fff"


# ---------------------------------------------------------------------------
# 2. 确定性伪向量（替代真实 Embedding 模型）
# ---------------------------------------------------------------------------
def mock_embeddings(texts: list[str], dim: int = 8) -> list[list[float]]:
    """基于文本哈希生成确定性伪向量，无需真实嵌入模型，维度固定 ``dim``。"""
    out: list[list[float]] = []
    for t in texts:
        digest = hashlib.sha256(t.encode("utf-8")).digest()
        vec = [((digest[i % len(digest)] / 255.0) - 0.5) * 2.0 for i in range(dim)]
        out.append(vec)
    return out


# ---------------------------------------------------------------------------
# 3. 启发式字段提取（从 prompt 中抽取用户输入 / 角色 / 节点）
# ---------------------------------------------------------------------------
def _extract_user_input(prompt: str) -> str:
    """从角色/剧情 prompt 中提取用户输入文本。"""
    m = re.search(r"输入[:：]\s*(.+)", prompt)
    if m:
        return m.group(1).strip()
    m = re.search(r"用户决策[:：]\s*(.+)", prompt)
    if m:
        return m.group(1).strip()
    return ""


def _extract_character(prompt: str, system: str = "") -> str:
    """从 prompt 中提取角色名（支持「角色 XXX视角」「当前角色：XXX」「扮演角色 XXX」）。"""
    text = f"{prompt}\n{system}"
    m = re.search(r"角色\s*([%sA-Za-z0-9_]+?)\s*视角" % _CN, text)
    if m:
        return m.group(1).strip()
    m = re.search(r"当前角色\s*[:：]\s*([%sA-Za-z0-9_]+)" % _CN, text)
    if m:
        return m.group(1).strip()
    m = re.search(r"扮演角色\s*([%sA-Za-z0-9_]+?)[\s。，,]" % _CN, text)
    if m:
        return m.group(1).strip()
    return "角色"


def _extract_node(prompt: str) -> str:
    """从 prompt 中提取当前时间节点（优先精确匹配世界状态 JSON 的 timeline_node 字段）。"""
    m = re.search(r'"timeline_node"\s*:\s*"([^"]+)"', prompt)
    if m:
        return m.group(1).strip()
    m = re.search(r"当前节点[:：]\s*([^\n，,]+)", prompt)
    if m:
        return m.group(1).strip()
    m = re.search(r"于节点\s*《?([^》]+?)》?\s*开启", prompt)
    if m:
        return m.group(1).strip()
    return "开篇"


# ---------------------------------------------------------------------------
# 4. 大模型「结构化模拟输出」构造
# ---------------------------------------------------------------------------
def mock_unified_payload(prompt: str, system: str = "") -> str:
    """构造一份「剧情 + 角色」统一的结构化模拟输出。

    同时包含角色演绎所需段落（对白/行动/心理）与剧情编排所需段落
    （叙事/选项/分支/状态变更），供两个 Agent 各自解析所需字段。
    """
    ui = _extract_user_input(prompt) or "（静默不语）"
    char = _extract_character(prompt, system)
    node = _extract_node(prompt)

    dialogue = f"{char} 捋须笑道：「{ui}？有意思，俺老孙便依你之言走一遭。」"
    action = "纵身一跃，金箍棒横在肩头，四下张望，眼放金光。"
    thought = "这世间蹊跷甚多，且看分明，莫教妖邪近了师父。"
    story = (
        f"时值《{node}》，{char} 听得你言：「{ui}」。\n"
        f"但见风云微动，前路未明。{char} 依你之意而行，周遭景物悄然生变，"
        f"一段新的因果就此牵起。"
    )
    options = ["继续观察四周", "与身边人攀谈", "依计行事"]

    state_changes: dict[str, Any] = {
        "character_updates": {char: {"mood": "沉吟"}},
        "relationship_updates": {},
        "event_flags": {"scene_shift": True},
        "faction_updates": {},
        "history_events": [f"{node}：{char} 依用户之意「{ui}」行动"],
    }

    return (
        f"【对白】\n{dialogue}\n"
        f"【行动】\n{action}\n"
        f"【心理】\n{thought}\n"
        f"【叙事】\n{story}\n"
        f"【选项】\n" + "\n".join(f"{i + 1}. {o}" for i, o in enumerate(options)) + "\n"
        f"【分支】{DEFAULT_BRANCH}\n"
        f"【状态变更】\n{json.dumps(state_changes, ensure_ascii=False)}"
    )
