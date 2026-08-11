"""Mock 模式全流程验证：零外部依赖（大模型/数据库/向量库）跑通 create_worldline + interact。

运行方式（需先设置 APP_MOCK=true）：
    APP_MOCK=true .venv/Scripts/python tests/test_mock_flow.py
或直接：
    .venv/Scripts/python tests/test_mock_flow.py   # 脚本顶部已注入环境变量
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# 必须在导入任何业务模块之前设置，否则 settings 会被缓存为默认值
os.environ.setdefault("APP_MOCK", "true")
# 将项目根目录加入导入路径（直接运行脚本时 tests/ 会成为入口目录）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.master_agent import MasterAgent
from app.schemas.request_response import ActionType, UserRequest


def run_mock_flow() -> dict:
    master = MasterAgent()

    # 1) 新世界线创建（角色 + 时间节点开局）
    create_req = UserRequest(
        user_id="u_test",
        worldline_id="wl_test",
        character_id="wukong",
        user_input="启程",
        action_type=ActionType.CREATE_WORLDLINE,
        novel_id="xiyouji",
        timeline_node="取经启程",
    )
    create_resp = asyncio.run(master.process(create_req))
    assert create_resp.code == 0, f"创建世界线失败: {create_resp.message}"
    assert create_resp.story_text, "开场叙事不应为空"
    assert create_resp.options, "应返回交互选项"

    # 2) 单轮交互主流程（11 步：审核→状态→记忆→RAG→角色→剧情→校验→落盘→记忆→组装）
    interact_req = UserRequest(
        user_id="u_test",
        worldline_id="wl_test",
        character_id="wukong",
        user_input="继续前行",
        action_type=ActionType.INTERACT,
    )
    interact_resp = asyncio.run(master.process(interact_req))
    assert interact_resp.code == 0, f"交互失败: {interact_resp.message}"
    assert interact_resp.story_text, "剧情文本不应为空"
    assert interact_resp.options, "应返回交互选项"

    return {
        "create": create_resp,
        "interact": interact_resp,
    }


if __name__ == "__main__":
    result = run_mock_flow()
    c, i = result["create"], result["interact"]
    print("=== Mock 全流程验证 ===")
    print(f"[create]  code={c.code} msg={c.message} node={c.current_node}")
    print(f"          story={c.story_text[:50]}...")
    print(f"[interact] code={i.code} msg={i.message} node={i.current_node}")
    print(f"          story={i.story_text[:50]}...")
    print(f"          options={i.options}")
    print(f"          state_changes={i.state_changes}")
    print("MOCK_FLOW_OK")
