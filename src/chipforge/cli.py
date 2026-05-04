from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

from .orchestrator import run_pipeline
from .workspace import ProjectWorkspace


def _print_json(payload: object) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def init_project(args: argparse.Namespace) -> int:
    workspace = ProjectWorkspace(Path(args.root))
    workspace.ensure()
    _print_json({"status": "created", "root": str(workspace.root)})
    return 0


def run_project(args: argparse.Namespace) -> int:
    record = run_pipeline(Path(args.root), max_parallel_gates=args.parallel)
    _print_json(record.to_dict())
    return 1 if record.status.value == "failed" else 0


def inspect_project(args: argparse.Namespace) -> int:
    workspace = ProjectWorkspace(Path(args.root))
    workspace.ensure()
    runs = sorted(workspace.runs_dir.iterdir(), key=lambda item: item.name)
    latest = runs[-1].name if runs else None
    _print_json(
        {
            "root": str(workspace.root),
            "input_hash": workspace.input_hash(),
            "runs": [item.name for item in runs],
            "latest_run": latest,
        }
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="chipforge", description="ChipForge AI-EDA orchestration core")
    subcommands = parser.add_subparsers(dest="command", required=True)

    init_cmd = subcommands.add_parser("init", help="Create a ChipForge workspace")
    init_cmd.add_argument("root", nargs="?", default="project")
    init_cmd.set_defaults(func=init_project)

    run_cmd = subcommands.add_parser("run", help="Run deterministic quality gates")
    run_cmd.add_argument("root", nargs="?", default="project")
    run_cmd.add_argument("--parallel", type=int, default=4, help="Maximum parallel gates")
    run_cmd.set_defaults(func=run_project)

    inspect_cmd = subcommands.add_parser("inspect", help="Inspect workspace state")
    inspect_cmd.add_argument("root", nargs="?", default="project")
    inspect_cmd.set_defaults(func=inspect_project)

    return parser


def main(argv: Iterable[str] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

