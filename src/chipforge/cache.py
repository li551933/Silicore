from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .models import GateResult


class GateCache:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.cache_dir / ("%s.json" % key)

    def get(self, key: str) -> Optional[GateResult]:
        path = self._path(key)
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        result = GateResult.from_dict(data)
        result.cached = True
        return result

    def put(self, key: str, result: GateResult) -> None:
        path = self._path(key)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(result.to_dict(), handle, indent=2, sort_keys=True)
            handle.write("\n")

