"""Check a recorded tool-use trace against a known-good run."""

import argparse
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path


def read_trace(path):
    try:
        trace = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc

    if not isinstance(trace, dict) or not isinstance(trace.get("calls"), list):
        raise ValueError(f"{path}: expected an object with a calls array")
    if not isinstance(trace.get("task"), str) or not trace["task"].strip():
        raise ValueError(f"{path}: expected a nonempty task string")
    for index, call in enumerate(trace["calls"], 1):
        if not (
            isinstance(call, dict)
            and isinstance(call.get("tool"), str)
            and call["tool"].strip()
            and isinstance(call.get("args"), dict)
            and call.get("status") in ("ok", "error")
        ):
            raise ValueError(
                f"{path}: call {index} needs a tool name, args object, "
                "and status of 'ok' or 'error'"
            )
    return trace


def signature(call):
    # Ignore object key order while keeping JSON true distinct from 1.
    return call["tool"], json.dumps(call["args"], sort_keys=True), call["status"]


def argument_changes(expected, actual):
    for key in sorted(expected.keys() | actual.keys()):
        before = json.dumps(expected[key], sort_keys=True) if key in expected else "<missing>"
        after = json.dumps(actual[key], sort_keys=True) if key in actual else "<missing>"
        if before != after:
            yield f"{key}: {before} -> {after}"


def compare(baseline, candidate):
    if baseline["task"] != candidate["task"]:
        raise ValueError("baseline and candidate must describe the same task")
    expected, actual = baseline["calls"], candidate["calls"]
    if any(call["status"] != "ok" for call in expected):
        raise ValueError("all baseline calls must have status 'ok'")

    # Anchor on exact calls so a retry doesn't shift every later comparison.
    matcher = SequenceMatcher(
        None, list(map(signature, expected)), list(map(signature, actual)), autojunk=False
    )
    differences = []
    for op, i, end_i, j, end_j in matcher.get_opcodes():
        if op == "equal":
            continue
        while i < end_i and j < end_j and expected[i]["tool"] == actual[j]["tool"]:
            label = f"candidate #{j + 1} {actual[j]['tool']}"
            if actual[j]["status"] == "error":
                differences.append(f"{label} failed")
            for change in argument_changes(expected[i]["args"], actual[j]["args"]):
                differences.append(f"{label} changed {change}")
            i += 1
            j += 1
        for index in range(i, end_i):
            differences.append(f"missing baseline #{index + 1} {expected[index]['tool']}")
        for index in range(j, end_j):
            call = actual[index]
            status = " (failed)" if call["status"] == "error" else ""
            differences.append(f"extra candidate #{index + 1} {call['tool']}{status}")

    return {
        "passed": not differences,
        "baseline_calls": len(expected),
        "candidate_calls": len(actual),
        "failed_calls": sum(call["status"] == "error" for call in actual),
        "differences": differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="known-good JSON trace")
    parser.add_argument("candidate", type=Path, help="JSON trace to evaluate")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args()
    try:
        report = compare(read_trace(args.baseline), read_trace(args.candidate))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        verdict = "PASS" if report["passed"] else "FAIL"
        print(f"{verdict}  {report['baseline_calls']} baseline calls, "
              f"{report['candidate_calls']} candidate calls, {report['failed_calls']} failed")
        for difference in report["differences"]:
            print(f"  - {difference}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
