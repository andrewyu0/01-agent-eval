"use strict";

// The restock example has one optional failed attempt before a successful retry.
// Align the retry with the baseline so subsequent calls keep their real numbers.
function align(baseline, candidate) {
  const columns = [];
  let i = 0;
  for (const [j, call] of candidate.entries()) {
    const extra = call.status === "error" || i >= baseline.length;
    columns.push({
      expected: extra ? null : baseline[i],
      actual: call,
      baselineNumber: extra ? null : i + 1,
      candidateNumber: j + 1,
    });
    if (!extra) i++;
  }
  while (i < baseline.length) {
    columns.push({ expected: baseline[i], actual: null, baselineNumber: i + 1 });
    i++;
  }
  return columns;
}

function compareCalls(columns) {
  const differences = [];
  for (const { expected, actual, baselineNumber, candidateNumber } of columns) {
    if (expected && expected.tool !== actual?.tool) {
      differences.push(`missing baseline #${baselineNumber} ${expected.tool}`);
    }
    if (!actual) continue;
    const label = `candidate #${candidateNumber} ${actual.tool}`;
    if (expected?.tool !== actual.tool) {
      const failed = actual.status === "error" ? " (failed)" : "";
      differences.push(`extra ${label}${failed}`);
      continue;
    }
    const keys = new Set([...Object.keys(expected.args), ...Object.keys(actual.args)]);
    for (const key of [...keys].sort()) {
      const before = JSON.stringify(expected.args[key]) ?? "<missing>";
      const after = JSON.stringify(actual.args[key]) ?? "<missing>";
      if (before !== after) {
        differences.push(`${label} changed ${key}: ${before} -> ${after}`);
      }
    }
  }
  return differences;
}

function evaluate(baseline, candidate, { removeFailed, fixUnits }) {
  const units = baseline.calls.find(call => call.tool === "draft_restock").args.units;
  const calls = candidate.calls
    .filter(call => !(removeFailed && call.tool === "check_inventory" && call.status === "error"))
    .map(call => fixUnits && call.tool === "draft_restock"
      ? { ...call, args: { ...call.args, units } }
      : call);
  const columns = align(baseline.calls, calls);
  const differences = compareCalls(columns);
  return {
    trace: { ...candidate, calls },
    columns,
    report: {
      passed: differences.length === 0,
      baseline_calls: baseline.calls.length,
      candidate_calls: calls.length,
      failed_calls: calls.filter(call => call.status === "error").length,
      differences,
    },
  };
}

if (typeof module !== "undefined") module.exports = { evaluate };
