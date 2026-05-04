from __future__ import annotations

import asyncio
import os
import subprocess
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .events import EventLog


MAX_CAPTURE_BYTES = 128 * 1024


class ExecutionBackend(str, Enum):
    LOCAL = "local"
    DOCKER = "docker"
    KUBERNETES = "kubernetes"


@dataclass(frozen=True)
class ToolCommand:
    argv: Sequence[str]
    cwd: Optional[str] = None
    env: Dict[str, str] = field(default_factory=dict)
    timeout_s: float = 900.0
    retries: int = 0
    backend: ExecutionBackend = ExecutionBackend.LOCAL
    docker_image: Optional[str] = None
    k8s_namespace: str = "chipforge"
    resources: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CommandResult:
    argv: List[str]
    backend: ExecutionBackend
    returncode: int
    stdout_tail: str
    stderr_tail: str
    duration_s: float
    attempts: int
    timed_out: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["backend"] = self.backend.value
        return data


class LocalCommandRunner:
    async def run(self, command: ToolCommand, event_log: Optional[EventLog] = None) -> CommandResult:
        attempts = max(1, command.retries + 1)
        last_result: Optional[CommandResult] = None
        for attempt in range(1, attempts + 1):
            if event_log:
                event_log.emit(
                    "tool_started",
                    backend=command.backend.value,
                    argv=list(command.argv),
                    attempt=attempt,
                    max_attempts=attempts,
                )
            result = await self._run_once(command, attempt)
            last_result = result
            if event_log:
                event_log.emit(
                    "tool_finished",
                    backend=command.backend.value,
                    returncode=result.returncode,
                    timed_out=result.timed_out,
                    attempt=attempt,
                    duration_s=result.duration_s,
                )
            if result.ok():
                return result
        assert last_result is not None
        return last_result

    async def _run_once(self, command: ToolCommand, attempt: int) -> CommandResult:
        started = time.perf_counter()
        env = os.environ.copy()
        env.update(command.env)
        try:
            process = await asyncio.create_subprocess_exec(
                *command.argv,
                cwd=command.cwd,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except PermissionError:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, self._run_once_sync, command, env, started, attempt)
        timed_out = False
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=command.timeout_s)
        except asyncio.TimeoutError:
            timed_out = True
            process.kill()
            stdout, stderr = await process.communicate()
        duration = time.perf_counter() - started
        return CommandResult(
            argv=list(command.argv),
            backend=command.backend,
            returncode=process.returncode if process.returncode is not None else -9,
            stdout_tail=_tail(stdout),
            stderr_tail=_tail(stderr),
            duration_s=duration,
            attempts=attempt,
            timed_out=timed_out,
        )

    def _run_once_sync(self, command: ToolCommand, env: Dict[str, str], started: float, attempt: int) -> CommandResult:
        timed_out = False
        process = subprocess.Popen(
            list(command.argv),
            cwd=command.cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            stdout, stderr = process.communicate(timeout=command.timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            stdout, stderr = process.communicate()
        duration = time.perf_counter() - started
        return CommandResult(
            argv=list(command.argv),
            backend=command.backend,
            returncode=process.returncode if process.returncode is not None else -9,
            stdout_tail=_tail(stdout or b""),
            stderr_tail=_tail(stderr or b""),
            duration_s=duration,
            attempts=attempt,
            timed_out=timed_out,
        )


class DockerCommandRunner:
    def __init__(self, local_runner: Optional[LocalCommandRunner] = None):
        self.local_runner = local_runner or LocalCommandRunner()

    async def run(self, command: ToolCommand, event_log: Optional[EventLog] = None) -> CommandResult:
        if not command.docker_image:
            raise ValueError("docker_image is required for Docker execution")
        cwd = Path(command.cwd or os.getcwd()).resolve()
        docker_argv = [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            "%s:/workspace" % cwd,
            "-w",
            "/workspace",
            command.docker_image,
        ] + list(command.argv)
        docker_command = ToolCommand(
            argv=docker_argv,
            cwd=str(cwd),
            env=command.env,
            timeout_s=command.timeout_s,
            retries=command.retries,
            backend=ExecutionBackend.DOCKER,
            resources=command.resources,
        )
        result = await self.local_runner.run(docker_command, event_log)
        return CommandResult(
            argv=result.argv,
            backend=ExecutionBackend.DOCKER,
            returncode=result.returncode,
            stdout_tail=result.stdout_tail,
            stderr_tail=result.stderr_tail,
            duration_s=result.duration_s,
            attempts=result.attempts,
            timed_out=result.timed_out,
            metadata={"image": command.docker_image, "workspace": str(cwd)},
        )


class KubernetesJobSpecBuilder:
    def build(self, command: ToolCommand, name: str) -> Dict[str, Any]:
        if not command.docker_image:
            raise ValueError("docker_image is required for Kubernetes execution")
        return {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {"name": name, "namespace": command.k8s_namespace},
            "spec": {
                "backoffLimit": command.retries,
                "template": {
                    "spec": {
                        "restartPolicy": "Never",
                        "containers": [
                            {
                                "name": "tool",
                                "image": command.docker_image,
                                "args": list(command.argv),
                                "env": [
                                    {"name": key, "value": value}
                                    for key, value in sorted(command.env.items())
                                ],
                                "resources": {"limits": command.resources},
                            }
                        ],
                    }
                },
            },
        }


def _tail(data: bytes) -> str:
    return data[-MAX_CAPTURE_BYTES:].decode("utf-8", errors="replace")
