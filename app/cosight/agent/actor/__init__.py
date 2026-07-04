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
#    License for the specific language governing permissions and limitations
#    under the License.

__all__ = [
    "TaskActorAgent",
    "OpenclawAgent",
    "NetworkDiagnosisActor",
    "create_task_actor_instance",
    "create_openclaw_instance",
]


def __getattr__(name):
    """Lazily import actor implementations.

    Generic actor imports can initialize browser tooling. Lazy exports keep
    lightweight network-diagnosis paths usable in restricted NOC environments.
    """
    if name == "TaskActorAgent":
        from app.cosight.agent.actor.task_actor import TaskActorAgent

        return TaskActorAgent
    if name == "create_task_actor_instance":
        from app.cosight.agent.actor.task_actor import create_task_actor_instance

        return create_task_actor_instance
    if name == "OpenclawAgent":
        from app.cosight.agent.actor.openclaw import OpenclawAgent

        return OpenclawAgent
    if name == "create_openclaw_instance":
        from app.cosight.agent.actor.openclaw import create_openclaw_instance

        return create_openclaw_instance
    if name == "NetworkDiagnosisActor":
        from app.cosight.agent.actor.network_diagnosis import NetworkDiagnosisActor

        return NetworkDiagnosisActor
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
