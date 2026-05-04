from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .hashing import content_hash, file_hash


WORKSPACE_DIRS = (
    "spec",
    "rtl",
    "tb",
    "constraints",
    "scripts",
    "runs",
    "reports",
    "artifacts",
    "signoff",
)

INPUT_DIRS = ("spec", "rtl", "tb", "constraints", "scripts")


class ProjectWorkspace:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def ensure(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for directory in WORKSPACE_DIRS:
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        (self.root / "artifacts" / "cache").mkdir(parents=True, exist_ok=True)

    @property
    def runs_dir(self) -> Path:
        return self.root / "runs"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    @property
    def artifacts_dir(self) -> Path:
        return self.root / "artifacts"

    @property
    def signoff_dir(self) -> Path:
        return self.root / "signoff"

    def new_run_id(self) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return "%s-%s" % (stamp, uuid.uuid4().hex[:10])

    def run_dir(self, run_id: str) -> Path:
        return self.runs_dir / run_id

    def input_hash(self) -> str:
        return content_hash(self.root, INPUT_DIRS)

    def list_files(self, directory: str, suffixes: Optional[Iterable[str]] = None) -> List[Path]:
        base = self.root / directory
        if not base.exists():
            return []
        suffix_set = set(suffixes or [])
        files = [path for path in base.rglob("*") if path.is_file()]
        if suffix_set:
            files = [path for path in files if path.suffix.lower() in suffix_set]
        return sorted(files)

    def write_json_atomic(self, path: Path, payload: Dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=path.name, suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(temp_name, str(path))
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def read_json(self, path: Path) -> Dict[str, Any]:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def artifact_hash(self, path: Path) -> str:
        return file_hash(path)

