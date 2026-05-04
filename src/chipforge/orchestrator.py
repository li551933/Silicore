from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Set

from .cache import GateCache
from .events import EventLog
from .gates import PipelineGate, default_gates, gate_by_id, tool_versions
from .hashing import cache_key
from .models import GateResult, GateStatus, RunRecord, RunStatus
from .workspace import ProjectWorkspace


class ToolchainOrchestrator:
    def __init__(self, max_parallel_gates: int = 4):
        self.max_parallel_gates = max(1, max_parallel_gates)

    async def run(self, project_root: Path, gates: Iterable[PipelineGate] = None) -> RunRecord:
        workspace = ProjectWorkspace(project_root)
        workspace.ensure()
        selected_gates = list(gates or default_gates())
        gate_map = gate_by_id(selected_gates)
        input_hash = workspace.input_hash()
        run_id = workspace.new_run_id()
        run_dir = workspace.run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "events.jsonl"
        event_log = EventLog(log_path)
        cache = GateCache(workspace.artifacts_dir / "cache")
        started_at = datetime.now(timezone.utc).isoformat()
        started = time.perf_counter()
        event_log.emit("run_started", run_id=run_id, input_hash=input_hash)

        results = await self._run_dag(selected_gates, gate_map, workspace, input_hash, event_log, cache)
        ordered = [results[gate.gate_id] for gate in selected_gates if gate.gate_id in results]
        status = self._overall_status(ordered)
        finished_at = datetime.now(timezone.utc).isoformat()

        record = RunRecord(
            run_id=run_id,
            project_root=str(workspace.root),
            status=status,
            input_hash=input_hash,
            tool_versions=tool_versions(),
            started_at=started_at,
            finished_at=finished_at,
            duration_s=time.perf_counter() - started,
            gates=ordered,
            logs=str(log_path),
            outputs={
                "run_record": str(run_dir / "run.json"),
                "summary": str(workspace.reports_dir / ("%s-summary.json" % run_id)),
            },
        )
        workspace.write_json_atomic(run_dir / "run.json", record.to_dict())
        workspace.write_json_atomic(workspace.reports_dir / ("%s-summary.json" % run_id), record.to_dict())
        event_log.emit("run_finished", run_id=run_id, status=status.value, duration_s=record.duration_s)
        return record

    async def _run_dag(
        self,
        gates: List[PipelineGate],
        gate_map: Dict[str, PipelineGate],
        workspace: ProjectWorkspace,
        input_hash: str,
        event_log: EventLog,
        cache: GateCache,
    ) -> Dict[str, GateResult]:
        pending: Set[str] = {gate.gate_id for gate in gates}
        running: Dict[str, asyncio.Task] = {}
        results: Dict[str, GateResult] = {}
        semaphore = asyncio.Semaphore(self.max_parallel_gates)

        async def execute(gate: PipelineGate) -> GateResult:
            async with semaphore:
                event_log.emit("gate_started", gate_id=gate.gate_id, name=gate.name)
                key = cache_key("gate", gate.gate_id, input_hash, tool_versions())
                if gate.cacheable:
                    cached = cache.get(key)
                    if cached is not None:
                        event_log.emit("gate_cache_hit", gate_id=gate.gate_id)
                        return cached
                result = await gate.action(workspace)
                if gate.cacheable:
                    cache.put(key, result)
                event_log.emit("gate_finished", gate_id=gate.gate_id, status=result.status.value)
                return result

        while pending or running:
            scheduled = False
            for gate_id in list(pending):
                gate = gate_map[gate_id]
                if not all(dep in results for dep in gate.depends_on):
                    continue
                blocking_deps = [
                    dep
                    for dep in gate.depends_on
                    if results[dep].status in {GateStatus.FAILED, GateStatus.SKIPPED}
                ]
                if blocking_deps:
                    results[gate_id] = GateResult(
                        gate_id=gate.gate_id,
                        name=gate.name,
                        status=GateStatus.SKIPPED,
                        duration_s=0.0,
                        summary="Skipped because dependency gate(s) failed or skipped: %s." % ", ".join(blocking_deps),
                    )
                    event_log.emit("gate_skipped", gate_id=gate_id, depends_on=blocking_deps)
                    pending.remove(gate_id)
                    scheduled = True
                    continue
                running[gate_id] = asyncio.create_task(execute(gate))
                pending.remove(gate_id)
                scheduled = True

            if not running:
                if not scheduled and pending:
                    unresolved = ", ".join(sorted(pending))
                    raise RuntimeError("Pipeline has unresolved dependencies: %s" % unresolved)
                continue

            done, _ = await asyncio.wait(running.values(), return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                gate_id = next(key for key, value in running.items() if value is task)
                try:
                    results[gate_id] = task.result()
                except Exception as exc:
                    event_log.emit("gate_error", gate_id=gate_id, error=str(exc))
                    results[gate_id] = GateResult(
                        gate_id=gate_id,
                        name=gate_map[gate_id].name,
                        status=GateStatus.FAILED,
                        duration_s=0.0,
                        summary="Gate raised an exception: %s" % exc,
                    )
                del running[gate_id]

        return results

    def _overall_status(self, results: List[GateResult]) -> RunStatus:
        statuses = {result.status for result in results}
        if GateStatus.FAILED in statuses:
            return RunStatus.FAILED
        if GateStatus.REVIEW_REQUIRED in statuses:
            return RunStatus.REVIEW_REQUIRED
        if GateStatus.WARNING in statuses or GateStatus.SKIPPED in statuses:
            return RunStatus.WARNING
        return RunStatus.PASSED


def run_pipeline(project_root: Path, max_parallel_gates: int = 4) -> RunRecord:
    return asyncio.run(ToolchainOrchestrator(max_parallel_gates=max_parallel_gates).run(project_root))

