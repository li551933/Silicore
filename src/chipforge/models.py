from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class GateStatus(str, Enum):
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"
    SKIPPED = "skipped"
    REVIEW_REQUIRED = "review_required"


class RunStatus(str, Enum):
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"
    REVIEW_REQUIRED = "review_required"


@dataclass(frozen=True)
class Issue:
    code: str
    severity: Severity
    message: str
    file: Optional[str] = None
    line: Optional[int] = None
    root_cause: str = ""
    suggestion: str = ""
    patch: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(frozen=True)
class Artifact:
    name: str
    path: str
    kind: str
    sha256: Optional[str] = None


@dataclass
class GateResult:
    gate_id: str
    name: str
    status: GateStatus
    duration_s: float
    summary: str
    issues: List[Issue] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    artifacts: List[Artifact] = field(default_factory=list)
    cached: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "name": self.name,
            "status": self.status.value,
            "duration_s": round(self.duration_s, 6),
            "summary": self.summary,
            "issues": [issue.to_dict() for issue in self.issues],
            "metrics": self.metrics,
            "artifacts": [asdict(artifact) for artifact in self.artifacts],
            "cached": self.cached,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GateResult":
        return cls(
            gate_id=data["gate_id"],
            name=data["name"],
            status=GateStatus(data["status"]),
            duration_s=float(data.get("duration_s", 0.0)),
            summary=data.get("summary", ""),
            issues=[
                Issue(
                    code=item["code"],
                    severity=Severity(item["severity"]),
                    message=item["message"],
                    file=item.get("file"),
                    line=item.get("line"),
                    root_cause=item.get("root_cause", ""),
                    suggestion=item.get("suggestion", ""),
                    patch=item.get("patch", ""),
                )
                for item in data.get("issues", [])
            ],
            metrics=dict(data.get("metrics", {})),
            artifacts=[
                Artifact(
                    name=item["name"],
                    path=item["path"],
                    kind=item["kind"],
                    sha256=item.get("sha256"),
                )
                for item in data.get("artifacts", [])
            ],
            cached=bool(data.get("cached", False)),
        )


@dataclass
class RunRecord:
    run_id: str
    project_root: str
    status: RunStatus
    input_hash: str
    tool_versions: Dict[str, str]
    started_at: str
    finished_at: str
    duration_s: float
    gates: List[GateResult]
    logs: str
    outputs: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "project_root": self.project_root,
            "status": self.status.value,
            "input_hash": self.input_hash,
            "tool_versions": self.tool_versions,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_s": round(self.duration_s, 6),
            "gates": [gate.to_dict() for gate in self.gates],
            "logs": self.logs,
            "outputs": self.outputs,
        }

