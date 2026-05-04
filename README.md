# ChipForge

ChipForge is a Python-driven AI-EDA workbench core for deterministic chip design,
verification, reporting, and signoff workflows.

This repository currently provides a production-oriented foundation:

- Reproducible project workspace layout
- Structured run metadata with input hashes, tool versions, logs, duration, and status
- Async DAG orchestration with dependency-aware parallel execution
- Deterministic file-content cache for repeatable gates
- RTL quality gate with syntax, width, latch-risk, loop, clock/reset checks
- Signoff review gate that never claims final signoff on behalf of AI
- Optional FastAPI application and a dependency-free CLI/core

## Quick Start

中文安装启动说明见 [docs/install_start_zh.md](docs/install_start_zh.md)。
完整项目教程见 [docs/chipforge_full_tutorial_zh.md](docs/chipforge_full_tutorial_zh.md)。

```powershell
python -m unittest discover -s tests
$env:PYTHONPATH="src"
python -m chipforge run project
python -m chipforge inspect project
```

Optional API:

```powershell
pip install -r requirements.txt
$env:PYTHONPATH="src"
uvicorn chipforge.api:create_app --factory --reload
```

## Workspace Contract

Each ChipForge project stores:

```text
spec/
rtl/
tb/
constraints/
scripts/
runs/
reports/
artifacts/
signoff/
```

Each run records:

- `run_id`
- tool versions
- input hash
- outputs and artifacts
- structured logs
- duration
- status

## Quality Gates

```text
Gate 1: Spec
Gate 2: RTL Lint
Gate 3: Simulation
Gate 4: Coverage
Gate 5: Synthesis
Gate 6: Timing
Gate 7: Physical
Gate 8: Signoff Review
```

AI can explain and suggest patches, but final signoff always requires human review.
