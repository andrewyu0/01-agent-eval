"""Check the browser demo against the CLI's comparator on the actual restock traces."""

import json
import shutil
import subprocess
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from agent_eval import compare, read_trace


ROOT = Path(__file__).resolve().parents[1]
RUN_DEMO = """
const {baseline, candidate} = require('./docs/fixtures.js');
const {evaluate} = require('./docs/trace.js');
const result = evaluate(baseline, candidate, JSON.parse(process.argv[1]));
console.log(JSON.stringify({baseline, candidate, result}));
"""


@unittest.skipUnless(shutil.which("node"), "Node.js is required for browser parity tests")
class DemoParity(unittest.TestCase):
    def test_all_corrections(self):
        baseline = read_trace(ROOT / "examples/baseline.json")
        candidate = read_trace(ROOT / "examples/candidate.json")
        requested_units = baseline["calls"][-1]["args"]["units"]
        for remove_failed, fix_units in product((False, True), repeat=2):
            options = {"removeFailed": remove_failed, "fixUnits": fix_units}
            with self.subTest(**options):
                output = subprocess.check_output(
                    ["node", "-e", RUN_DEMO, json.dumps(options)], cwd=ROOT, text=True
                )
                demo = json.loads(output)
                # The browser fixtures must match the files even after applying edits.
                self.assertEqual(demo["baseline"], baseline)
                self.assertEqual(demo["candidate"], candidate)

                expected = deepcopy(candidate)
                if remove_failed:
                    del expected["calls"][1]  # Keep the successful inventory retry.
                if fix_units:
                    expected["calls"][-1]["args"]["units"] = requested_units

                self.assertEqual(demo["result"]["trace"], expected)
                self.assertEqual(demo["result"]["report"], compare(baseline, expected))
