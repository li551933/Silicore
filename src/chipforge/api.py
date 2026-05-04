from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .orchestrator import run_pipeline
from .workspace import ProjectWorkspace


def create_app() -> Any:
    try:
        from fastapi import FastAPI
        from pydantic import BaseModel
    except ImportError as exc:
        raise RuntimeError("Install API dependencies with: pip install -r requirements.txt") from exc

    class ProjectRequest(BaseModel):
        root: str = "project"

    app = FastAPI(
        title="ChipForge Enterprise",
        version="0.1.0",
        description="Production-grade AI-assisted chip design, verification, and signoff platform.",
    )

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok", "service": "chipforge"}

    @app.post("/projects/init")
    def init_project(request: ProjectRequest) -> Dict[str, str]:
        workspace = ProjectWorkspace(Path(request.root))
        workspace.ensure()
        return {"status": "created", "root": str(workspace.root)}

    @app.post("/runs")
    def create_run(request: ProjectRequest) -> Dict[str, Any]:
        record = run_pipeline(Path(request.root))
        return record.to_dict()

    @app.get("/runs/{run_id}")
    def get_run(run_id: str, root: str = "project") -> Dict[str, Any]:
        workspace = ProjectWorkspace(Path(root))
        return workspace.read_json(workspace.run_dir(run_id) / "run.json")

    return app

