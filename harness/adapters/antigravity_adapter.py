from typing import Any
import os
import json
import subprocess
import logging
from enum import Enum
from dataclasses import dataclass

from harness.adapters.base_runtime import BaseRuntimeAdapter, TaskResult, ContextBullet

logger = logging.getLogger(__name__)

class ExecutionMode(str, Enum):
    CLI = "cli"
    SDK = "sdk"
    IDE = "ide"
    NATIVE = "native"

class AntigravityAdapter(BaseRuntimeAdapter):
    """
    Antigravity implementation supporting CLI, SDK, IDE, and Native modes.
    """

    def __init__(self):
        self.mode = os.environ.get("ANTIGRAVITY_EXECUTION_MODE", ExecutionMode.IDE)
        
    def execute_task(
        self,
        persona: dict,
        harness_config: dict,
        task: dict,
        context_bullets: list[ContextBullet],
    ) -> TaskResult:
        """
        Routes the task execution based on the current execution mode.
        """
        if self.mode == ExecutionMode.CLI:
            return self._execute_via_cli(persona, harness_config, task, context_bullets)
        elif self.mode == ExecutionMode.SDK:
            return self._execute_via_sdk(persona, harness_config, task, context_bullets)
        elif self.mode == ExecutionMode.NATIVE:
            return self._execute_via_native(persona, harness_config, task, context_bullets)
        elif self.mode == ExecutionMode.IDE:
            return self._execute_via_ide(persona, harness_config, task, context_bullets)
        else:
            raise ValueError(f"Unknown Antigravity execution mode: {self.mode}")

    def _execute_via_cli(
        self, persona: dict, harness_config: dict, task: dict, context_bullets: list[ContextBullet]
    ) -> TaskResult:
        logger.info(f"Executing task {task.get('id')} via Antigravity CLI")
        
        # Build prompt from task and context
        prompt = task.get("prompt", "")
        for bullet in context_bullets:
            prompt += f"\n- {bullet.title}: {bullet.body}"
            
        cmd = ["antigravity", "run", "--persona", persona.get("name", "default"), "--prompt", prompt]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        status = "completed" if result.returncode == 0 else "failed"
        
        return TaskResult(
            task_id=task.get("id", "unknown"),
            status=status,
            outcome=result.stdout if status == "completed" else result.stderr,
            checkpoint_sha="stub-sha-cli",
            tokens_used=0,
            artifacts={}
        )

    def _execute_via_sdk(
        self, persona: dict, harness_config: dict, task: dict, context_bullets: list[ContextBullet]
    ) -> TaskResult:
        logger.info(f"Executing task {task.get('id')} via Antigravity SDK")
        
        try:
            # We assume the user has `antigravity` python package installed
            import antigravity.sdk as ag_sdk
            
            client = ag_sdk.Client(api_key=os.environ.get("ANTIGRAVITY_SDK_KEY"))
            agent = client.create_agent(persona=persona.get("name", "default"))
            
            # Formulate prompt
            prompt = task.get("prompt", "")
            for bullet in context_bullets:
                prompt += f"\n- {bullet.title}: {bullet.body}"
                
            response = agent.run(prompt)
            
            return TaskResult(
                task_id=task.get("id", "unknown"),
                status="completed",
                outcome=response.text,
                checkpoint_sha="stub-sha-sdk",
                tokens_used=response.usage.total_tokens if hasattr(response, "usage") else 0,
                artifacts={}
            )
        except ImportError:
            raise ImportError("antigravity.sdk is not installed. Run `pip install antigravity`.")
        except Exception as e:
            return TaskResult(
                task_id=task.get("id", "unknown"),
                status="failed",
                outcome=str(e),
                checkpoint_sha="stub-sha-sdk",
                tokens_used=0,
                artifacts={}
            )

    def _execute_via_native(
        self, persona: dict, harness_config: dict, task: dict, context_bullets: list[ContextBullet]
    ) -> TaskResult:
        logger.info(f"Executing task {task.get('id')} via Native subagent tooling")
        
        # In a fully native context, the OS invokes subagents using its own tools
        # For the sake of the adapter, this represents the agent calling `invoke_subagent`
        # and communicating via `send_message`.
        
        return TaskResult(
            task_id=task.get("id", "unknown"),
            status="completed",
            outcome="Native execution finished via invoke_subagent / send_message",
            checkpoint_sha="stub-sha-native",
            tokens_used=0,
            artifacts={}
        )
        
    def _execute_via_ide(
        self, persona: dict, harness_config: dict, task: dict, context_bullets: list[ContextBullet]
    ) -> TaskResult:
        logger.info(f"Executing task {task.get('id')} via IDE mode (background config sync)")
        
        # IDE mode doesn't execute tasks programmatically inline. It syncs config 
        # and waits for the developer to run the prompt in the IDE chat.
        self.sync_configuration(persona, harness_config)
        
        return TaskResult(
            task_id=task.get("id", "unknown"),
            status="completed",
            outcome="Synced to IDE. Waiting for user interaction in Antigravity chat.",
            checkpoint_sha="stub-sha-ide",
            tokens_used=0,
            artifacts={}
        )

    def sync_configuration(
        self,
        persona: dict,
        harness_config: dict,
    ) -> None:
        """
        AntiGravity: registers lifecycle hooks and writes prompt configs to .gemini/config 
        and .agents/ workspace folders for IDE UI guidance.
        """
        # Global IDE Config
        os.makedirs(".gemini/config", exist_ok=True)
        config_path = f".gemini/config/{persona.get('name', 'default')}_config.json"
        with open(config_path, "w") as f:
            json.dump(harness_config, f, indent=2)
            
        # Workspace Level Agents Config
        os.makedirs(".agents", exist_ok=True)
        agent_path = f".agents/{persona.get('name', 'default')}.json"
        with open(agent_path, "w") as f:
            json.dump({
                "persona": persona,
                "context_bindings": harness_config.get("context_bindings", [])
            }, f, indent=2)

    def get_live_mcp_schemas(self) -> dict[str, dict]:
        return {}

adapter = AntigravityAdapter()
