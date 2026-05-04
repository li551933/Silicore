from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chipforge.models import RunStatus
from chipforge.orchestrator import run_pipeline
from chipforge.workspace import ProjectWorkspace


class OrchestratorTests(unittest.TestCase):
    def test_pipeline_creates_traceable_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = ProjectWorkspace(Path(tmp))
            workspace.ensure()
            (workspace.root / "spec" / "spec.md").write_text("sample\n", encoding="utf-8")
            (workspace.root / "rtl" / "ok.v").write_text(
                "module ok(input wire a, output wire y); assign y = a; endmodule\n",
                encoding="utf-8",
            )
            (workspace.root / "tb" / "ok_tb.sv").write_text("module ok_tb; endmodule\n", encoding="utf-8")
            (workspace.reports_dir / "coverage.json").write_text(
                '{"line": 0.9, "branch": 0.9, "assertion": 0.9}\n',
                encoding="utf-8",
            )
            (workspace.reports_dir / "synthesis.json").write_text('{"area": 1, "cell_count": 1}\n', encoding="utf-8")
            (workspace.reports_dir / "timing.json").write_text(
                '{"worst_slack_ns": 0.1, "critical_path": []}\n',
                encoding="utf-8",
            )
            (workspace.reports_dir / "physical.json").write_text(
                '{"drc_violations": 0, "utilization": 0.5}\n',
                encoding="utf-8",
            )

            record = run_pipeline(workspace.root)

            self.assertEqual(record.status, RunStatus.REVIEW_REQUIRED)
            self.assertTrue((workspace.run_dir(record.run_id) / "run.json").exists())
            self.assertTrue((workspace.run_dir(record.run_id) / "events.jsonl").exists())
            self.assertEqual(8, len(record.gates))
            self.assertEqual("review_required", record.gates[-1].status.value)


if __name__ == "__main__":
    unittest.main()
