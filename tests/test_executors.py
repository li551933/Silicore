from pathlib import Path
import asyncio
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chipforge.executors import LocalCommandRunner, ToolCommand


class ExecutorTests(unittest.TestCase):
    def test_local_runner_executes_command(self):
        async def scenario():
            command = ToolCommand(argv=[sys.executable, "-c", "print('chipforge')"], timeout_s=5)
            return await LocalCommandRunner().run(command)

        result = asyncio.run(scenario())
        self.assertTrue(result.ok())
        self.assertIn("chipforge", result.stdout_tail)

    def test_local_runner_reports_timeout(self):
        async def scenario():
            command = ToolCommand(
                argv=[sys.executable, "-c", "import time; time.sleep(2)"],
                timeout_s=0.1,
            )
            return await LocalCommandRunner().run(command)

        result = asyncio.run(scenario())
        self.assertTrue(result.timed_out)
        self.assertNotEqual(0, result.returncode)


if __name__ == "__main__":
    unittest.main()

