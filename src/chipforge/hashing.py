from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


IGNORED_DIRS = {".git", ".chipforge", "__pycache__", "runs", "reports", "artifacts", "signoff"}


def stable_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(data: str) -> str:
    return sha256_bytes(data.encode("utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_input_files(root: Path, include_dirs: Sequence[str]) -> Iterable[Path]:
    for directory in include_dirs:
        base = root / directory
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if any(part in IGNORED_DIRS for part in path.relative_to(root).parts):
                continue
            yield path


def content_hash(root: Path, include_dirs: Sequence[str]) -> str:
    digest = hashlib.sha256()
    for path in iter_input_files(root, include_dirs):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_hash(path).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


def cache_key(*parts: Any) -> str:
    return sha256_text(stable_json(parts))


def hash_mapping(data: Mapping[str, Any]) -> str:
    return sha256_text(stable_json(dict(data)))

