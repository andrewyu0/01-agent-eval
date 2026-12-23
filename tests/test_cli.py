import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SEARCH = {"tool": "search", "args": {"q": "abc"}, "status": "ok"}
READ = {"tool": "read", "args": {"id": 1}, "status": "ok"}
BASELINE = {"task": "Read the first result", "calls": [SEARCH, READ]}


class TraceCLI(unittest.TestCase):
    def compare(self, candidate):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("baseline.json", "candidate.json")]
            for path, trace in zip(paths, (BASELINE, candidate)):
                path.write_text(json.dumps(trace), encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-m", "agent_eval", *paths, "--json"],
                cwd=ROOT, text=True, capture_output=True,
            )

    def test_matching_calls(self):
        result = self.compare(BASELINE)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertIs(report["passed"], True)
        self.assertEqual(report["differences"], [])

    def test_regressions(self):
        changed = dict(SEARCH, args={"q": "xyz"})
        failed = dict(SEARCH, status="error")
        for calls, errors in [
            ([changed, READ], 0),
            ([READ, SEARCH], 0),
            ([failed, SEARCH, READ], 1),
        ]:
            with self.subTest(calls=calls):
                result = self.compare(dict(BASELINE, calls=calls))
                self.assertEqual(result.returncode, 1, result.stderr)
                report = json.loads(result.stdout)
                self.assertIs(report["passed"], False)
                self.assertEqual(report["baseline_calls"], 2)
                self.assertEqual(report["candidate_calls"], len(calls))
                self.assertEqual(report["failed_calls"], errors)
                self.assertTrue(report["differences"])

    def test_invalid_inputs(self):
        for trace in [dict(BASELINE, task="Other task"), dict(BASELINE, calls=[{}])]:
            with self.subTest(trace=trace):
                result = self.compare(trace)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_demo_reports_retry_and_wrong_quantity(self):
        result = subprocess.run(
            [sys.executable, "-m", "agent_eval", "examples/baseline.json",
             "examples/candidate.json"],
            cwd=ROOT, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("check_inventory (failed)", result.stdout)
        self.assertIn("units: 12 -> 21", result.stdout)


if __name__ == "__main__":
    unittest.main()
