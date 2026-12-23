# Agent Eval

Compare two recorded agent runs and see which tool calls changed. This CLI checks the order of calls, their arguments, and whether they succeeded. It runs offline with the Python standard library.

**[Try the interactive restock demo](https://andrewyu.co/01-agent-eval/)** · Remove the failed inventory check or restore the quantity from 21 to 12. Either change alone still fails. Apply both to match the baseline, then open **CLI output** to see the report.

## Try it

From the repository root, run with Python 3.10 or newer.

```sh
python3 -m agent_eval examples/baseline.json examples/candidate.json
```

The example agent should draft a restock request for 12 units. It retries a failed inventory check and drafts a request for 21. The command intentionally exits with code 1.

```text
FAIL  3 baseline calls, 4 candidate calls, 1 failed
  - extra candidate #2 check_inventory (failed)
  - candidate #4 draft_restock changed units: 12 -> 21
```

For a passing run with machine-readable output, compare the baseline to itself.

```sh
python3 -m agent_eval examples/baseline.json examples/baseline.json --json
```

## Evaluate your own traces

Save each run as a JSON file with the same task text and an ordered list of calls.

```json
{
  "task": "Check stock for KITE-42",
  "calls": [
    {"tool": "check_inventory", "args": {"sku": "KITE-42"}, "status": "ok"}
  ]
}
```

Use a known-good run as the first file. Every baseline call must have status `ok`. Candidate calls can have status `ok` or `error`. Object key order is ignored. Extra calls, missing calls, retries, reordered calls, and changed arguments fail the check.

This is a strict regression check. It doesn't judge final answers or decide whether a different tool sequence was equally effective. Reports can include argument values, so redact sensitive data before sharing them.

| Exit code | Meaning |
| --- | --- |
| `0` | Calls match |
| `1` | Tool use differs |
| `2` | Invalid input, unreadable file, or mismatched tasks |

## Browser demo and tests

Open [docs/index.html](docs/index.html) locally in a browser, even offline. The JavaScript demo handles the two bundled restock traces. Edits stay in memory. Use the Python CLI for other tasks and traces.

Run `python3 -m unittest discover -s tests -v`. With Node.js installed, the suite also checks the bundled fixtures and compares all four correction states with Python's `agent_eval.compare`. Without Node.js, the browser parity test is skipped.

If the examples change, run `python3 scripts/sync_fixtures.py` to regenerate [docs/fixtures.js](docs/fixtures.js), then rerun the tests. GitHub Pages serves [docs/](docs/) directly from `main`.
