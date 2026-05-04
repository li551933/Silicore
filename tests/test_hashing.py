from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chipforge.hashing import content_hash
from chipforge.workspace import ProjectWorkspace


class HashingTests(unittest.TestCase):
    def test_content_hash_changes_only_on_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = ProjectWorkspace(Path(tmp))
            workspace.ensure()
            (workspace.root / "rtl" / "a.v").write_text("module a; endmodule\n", encoding="utf-8")
            first = content_hash(workspace.root, ("rtl",))
            (workspace.root / "runs" / "ignored.txt").write_text("noise\n", encoding="utf-8")
            self.assertEqual(first, content_hash(workspace.root, ("rtl",)))
            (workspace.root / "rtl" / "a.v").write_text("module a2; endmodule\n", encoding="utf-8")
            self.assertNotEqual(first, content_hash(workspace.root, ("rtl",)))


if __name__ == "__main__":
    unittest.main()
