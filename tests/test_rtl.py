from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chipforge.models import GateStatus
from chipforge.rtl import RTLQualityAnalyzer
from chipforge.workspace import ProjectWorkspace


class RTLAnalyzerTests(unittest.TestCase):
    def test_detects_width_mismatch_and_latch_risk(self):
        text = """
module bad(input wire [7:0] a, output reg [3:0] y);
always @* begin
  if (a[0]) begin
    y = a;
  end
end
assign y = a;
endmodule
"""
        with tempfile.TemporaryDirectory() as tmp:
            workspace = ProjectWorkspace(Path(tmp))
            workspace.ensure()
            path = workspace.root / "rtl" / "bad.v"
            path.write_text(text, encoding="utf-8")
            result = RTLQualityAnalyzer().analyze_workspace(workspace)
            codes = {issue.code for issue in result.issues}
            self.assertEqual(result.status, GateStatus.FAILED)
            self.assertIn("RTL030", codes)
            self.assertIn("RTL050", codes)

    def test_clean_sample_passes(self):
        text = """
module ok(input wire [7:0] a, input wire [7:0] b, output wire [7:0] y);
assign y = a;
endmodule
"""
        issues, _ = RTLQualityAnalyzer().analyze_file(Path("ok.v"), text)
        self.assertEqual([], issues)


if __name__ == "__main__":
    unittest.main()
