"use strict";

const { baseline, candidate } = fixtures;
const edits = { removeFailed: false, fixUnits: false };
const requested = baseline.calls.find(call => call.tool === "draft_restock").args.units;
const original = candidate.calls.find(call => call.tool === "draft_restock").args.units;
const byId = id => document.getElementById(id);

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function icon(name, className = "icon") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", "#" + name);
  svg.setAttribute("class", className);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

function callNode(call, number) {
  if (!call) return element("div", "gap", "No call");
  const { tool, args, status } = call;
  const failed = status === "error";
  const changed = tool === "draft_restock" && args.units !== requested;
  const kind = failed ? "failed" : changed ? "changed" : "normal";
  const art = { find_warehouse: "warehouse", check_inventory: "inventory", draft_restock: "draft" };
  const label = failed ? "Failed" : args.name ?? (args.units != null ? args.units + " units" : args.sku);
  const node = element("div", "node " + kind);
  const meta = element("div", "meta");
  meta.append(icon(art[tool], "art"), element("span", "number", "#" + number));
  const value = element("div", "value");
  if (!failed) value.append(element("span", "sr-only", "Succeeded, "));
  value.append(icon(failed ? "error" : "check"), label);
  node.append(meta, element("code", "tool", tool), value);
  return node;
}

function lane(name, count, cells) {
  const row = element("div", "lane");
  const label = element("h2", "lane-label", name + " ");
  label.append(element("span", "", count + " calls"));
  row.append(label, ...cells);
  return row;
}

function change(id, fixed, title, description, action, undo) {
  const row = byId(id);
  row.classList.toggle("resolved", fixed);
  row.querySelector(".marker").replaceChildren(icon(fixed ? "check" : id === "retry" ? "error" : "warning"));
  row.querySelector("h3").textContent = title;
  row.querySelector("p").replaceChildren(...description);
  row.querySelector("button").textContent = fixed ? undo : action;
}

function render() {
  const { columns, report } = evaluate(baseline, candidate, edits);
  const { passed, differences, failed_calls, baseline_calls, candidate_calls } = report;
  const verdict = passed ? "PASS" : "FAIL";
  const count = differences.length;
  byId("verdict").className = passed ? "pass" : "fail";
  byId("verdict").replaceChildren(
    icon(passed ? "check" : "error"), verdict,
    element("span", "sr-only", `, ${count} difference${count === 1 ? "" : "s"}`)
  );
  byId("count").textContent = count;
  byId("traces").style.setProperty("--steps", columns.length);
  byId("traces").replaceChildren(
    lane("Baseline", baseline_calls, columns.map(c => callNode(c.expected, c.baselineNumber))),
    lane("Candidate", candidate_calls, columns.map(c => callNode(c.actual, c.candidateNumber)))
  );

  const attempt = columns.find(c => c.actual?.status === "error");
  const draft = columns.find(c => c.actual?.tool === "draft_restock");
  const units = draft.actual.args.units;
  change("retry", !attempt, attempt ? "Extra failed call" : "Failed call removed",
    attempt
      ? [`Candidate #${attempt.candidateNumber} · `, element("code", "", attempt.actual.tool), " failed before the successful retry."]
      : ["Only the successful ", element("code", "", "check_inventory"), " call remains."],
    "Remove failed call", "Undo removal");
  change("quantity", units === requested, units === requested ? "Quantity restored" : "Changed quantity",
    [`Candidate #${draft.candidateNumber} · `, element("code", "", draft.actual.tool),
      units === requested ? ` now requests ${units} units.` : ` · ${requested} → ${units} units`],
    `Restore ${requested} units`, `Undo to ${original} units`);

  byId("output").textContent = [
    `${verdict}  ${baseline_calls} baseline calls, ${candidate_calls} candidate calls, ${failed_calls} failed`,
    ...differences.map(d => "  - " + d),
  ].join("\n");
}

byId("task").textContent = baseline.task;
byId("remove-failed").onclick = () => {
  edits.removeFailed = !edits.removeFailed;
  render();
};
byId("fix-units").onclick = () => {
  edits.fixUnits = !edits.fixUnits;
  render();
};
byId("reset").onclick = () => {
  edits.removeFailed = edits.fixUnits = false;
  render();
};
byId("view-cli").onclick = () => byId("cli").showModal();
render();
