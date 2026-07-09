from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

@dataclass
class TaskResult:
    task_id: str
    status: str            # completed | failed
    outcome: str | None
    checkpoint_sha: str    # Entire.io git sha
    tokens_used: int
    artifacts: dict[str, str]  # artifact_name -> file_path

@dataclass
class ContextBullet:
    id: str
    title: str
    body: str
    weight: float
    source_ids: list[str]

class BaseRuntimeAdapter(ABC):
    """
    All provider-specific runtimes implement this.
    The harness core never calls provider APIs directly.
    """

    @abstractmethod
    def execute_task(
        self,
        persona: dict,
        harness_config: dict,
        task: dict,
        context_bullets: list[ContextBullet],
    ) -> TaskResult: ...

    @abstractmethod
    def sync_configuration(
        self,
        persona: dict,
        harness_config: dict,
    ) -> None:
        """
        Claude Code: writes CLAUDE.md
        Cursor: compiles .cursor/rules/*
        AntiGravity: registers lifecycle hooks
        """
        ...

    @abstractmethod
    def get_live_mcp_schemas(self) -> dict[str, dict]: ...
