# Copyright 2025 ZTE Corporation.
# All Rights Reserved.
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing limitations under the License.

"""Actor 注册表：供意图分类与派发使用。

支持通过环境变量配置哪些 actor 可参与意图选择：

- COSIGHT_ENABLED_ACTORS：逗号分隔的 agent_id 列表，例如 "task_actor,openclaw"。
  未配置时，默认启用所有已注册的 actor。
"""

import importlib
import os
from typing import List, Tuple, Type, Optional

from app.common.logger_util import logger

# (agent_id, description, import_path); Openclaw 的 id 用于过滤
_REGISTRY: List[Tuple[str, str, str]] = [
    (
        "network_diagnosis",
        "NOC-facing communication-network RCA and closed-loop execution actor for 5G/LTE/RAN/Core/Transport incidents.",
        "app.cosight.agent.actor.network_diagnosis:NetworkDiagnosisActor",
    ),
    (
        "task_actor",
        "深度洞察执行器。主要实现深度洞察功能：收集资料、分析归纳、生成深度洞察报告与可视化，"
        "使用 CoSight 内置工具链（搜索、汇总、整合等）。"
        "不负责创建技能、安排定时任务或本地文件/命令执行；"
        "当步骤涉及「创建技能」「安排定时任务」「生成可执行技能包」或本地文件遍历/批量操作时，应选择 openclaw 执行器。",
        "app.cosight.agent.actor.task_actor:TaskActorAgent",
    ),
    (
        "openclaw",
        "安排定时任务与创建技能的个人助手（OpenClaw）。负责安排定时任务、创建可执行技能、"
        "生成技能包或 HTML/脚本演示，以及对本地文件系统进行操作（遍历目录、读写文件、执行命令等）。"
        "当步骤涉及「创建技能」「安排定时任务」「生成 HTML/技能包」「整合生成完整的人物生平/专题 HTML 生成技能」"
        "或「编写可复用脚本/技能」时，应选择本执行器。",
        "app.cosight.agent.actor.openclaw:OpenclawAgent",
    ),
]

# 默认执行器：也可以将其包含/排除在 COSIGHT_ENABLED_ACTORS 中
_DEFAULT_AGENT_ID = "task_actor"


def _get_enabled_actor_ids_from_env() -> Optional[set]:
    """从环境变量 COSIGHT_ENABLED_ACTORS 读取允许参与意图分类的 actor 列表。

    返回值：
        - set([...])：启用的 agent_id 集合
        - None：未配置环境变量，表示“全部启用”
    """
    raw = os.environ.get("COSIGHT_ENABLED_ACTORS") or os.environ.get("cosight_enabled_actors")
    if not raw:
        return None
    # 允许形如 "task_actor, openclaw"
    enabled = {item.strip() for item in raw.split(",") if item.strip()}
    return enabled or None


def get_registered_actors(openclaw_available: bool = True) -> List[Tuple[str, str]]:
    """
    返回可供意图分类使用的 (agent_id, description) 列表。
    当 openclaw_available 为 False 时，不包含 OpenclawAgent，避免分类选中不可用 agent。
    """
    enabled_ids = _get_enabled_actor_ids_from_env()

    result = []
    for agent_id, description, _import_path in _REGISTRY:
        # 若配置了启用列表，则只保留在列表中的 actor
        if enabled_ids is not None and agent_id not in enabled_ids:
            continue

        if agent_id == "openclaw" and not openclaw_available:
            continue
        result.append((agent_id, description))
    return result


def get_actor_class(agent_id: str) -> Optional[Type]:
    """根据 agent_id 返回对应的 Actor 类，未找到时返回 None。"""
    for aid, _, import_path in _REGISTRY:
        if aid == agent_id:
            module_name, class_name = import_path.split(":", 1)
            module = importlib.import_module(module_name)
            return getattr(module, class_name)
    logger.warning(f"Unknown agent_id in registry: {agent_id}")
    return None


def get_default_agent_id() -> str:
    """返回默认 agent_id（用于 fallback）。"""
    return _DEFAULT_AGENT_ID
