"use strict";

const byId = (id) => document.getElementById(id);
const base = "/v1/buyer-dossiers";
const digestPattern = /^[a-f0-9]{64}$/;
const count = new Intl.NumberFormat("en");
const statusLabel = (value) => value[0].toUpperCase() + value.slice(1).replaceAll("_", " ");
const pageKey = (row) => row.run_id + "/" + row.page_number;

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function render(dossier, scope) {
  const shared = dossier.version === "nima-buyer-dossier-shared-v1";
  if (!shared && dossier.version !== "nima-buyer-dossier-v1") throw new Error("Unrecognized dossier");
  byId("privacy-note").hidden = !shared;
  const report = dossier.readout;
  const result = report.metric.result;
  const pages = new Map(report.verified_pages.map((page) => [pageKey(page), page]));
  const originals = new Map(dossier.originals.map((original) => [original.sha256, original]));
  const decisions = new Map(result.records.map((record) => [record.source_id, record]));
  const witnesses = new Map();
  for (const row of report.evidence) {
    if (row.selection !== "selected") continue;
    if (!witnesses.has(row.source_id)) witnesses.set(row.source_id, []);
    witnesses.get(row.source_id).push(row);
  }

  byId("buyer").textContent = "Reported buyer " + report.request.buyer;
  byId("dossier-title").textContent = dossier.label;
  const captures = report.request.run_ids.length;
  byId("cutoff").textContent =
    "KIMDIS contracts · Observation cutoff " + new Date(report.request.observation_cutoff).toLocaleString("en", {
      dateStyle: "medium", timeStyle: "short", timeZone: "UTC",
    }) + " UTC · " + captures + (captures === 1 ? " selected capture" : " selected captures");
  byId("fitness").textContent = statusLabel(dossier.assessment.assessment.status);
  byId("insight").textContent = statusLabel(dossier.insight_status);
  byId("freshness").textContent = statusLabel(report.quality.source_current);
  const coverage = byId("coverage-summary");
  coverage.className = "coverage-summary";
  coverage.replaceChildren(
    element("strong", count.format(result.resolved_records) + " of " + count.format(result.buyer_records)),
    document.createTextNode(" captured publications included in supplier counts"),
  );
  const excluded = element("span", count.format(result.unresolved_records) + " excluded from supplier counts");
  excluded.className = "muted";
  coverage.append(excluded);

  function publication(sourceId) {
    const record = element("li");
    record.className = "publication";
    const heading = element("div");
    heading.className = "publication-heading";
    heading.append(element("h3", sourceId));
    if ((decisions.get(sourceId)?.supplier_keys.length ?? 0) > 1) {
      const joint = element("span", "Joint participation");
      joint.className = "joint";
      heading.append(joint);
    }
    record.append(heading);
    for (const row of witnesses.get(sourceId) || []) {
      const block = element("div");
      block.className = "witness";
      const fields = element("dl");
      // Without the original file, a position inside it would lead nowhere.
      if (!shared) fields.append(element("dt", "JSON location"), element("dd", row.json_pointer));
      block.append(fields);
      const page = pages.get(pageKey(row));
      const digest = page?.raw_sha256;
      const url = scope + "/originals/" + digest;
      if (typeof digest === "string" && digestPattern.test(digest) && originals.get(digest)?.url === url) {
        const link = element("a", "Download original JSON");
        link.href = url;
        link.setAttribute("aria-label", "Download original JSON for " + sourceId + " at " + row.json_pointer);
        block.append(link);
      }
      record.append(block);
      const observed = element("p", "Observed " + row.observed_at);
      observed.className = "observed";
      record.append(observed);
    }
    return record;
  }

  let selected = null;
  const rows = new Map();
  byId("supplier-rows").replaceChildren();
  byId("evidence-list").replaceChildren();
  function selectSupplier(supplier, emptyMessage = "") {
    if (selected) {
      selected.row.classList.remove("is-selected");
      selected.button.setAttribute("aria-pressed", "false");
    }
    selected = supplier ? rows.get(supplier.supplier_key) : null;
    byId("evidence-jump").hidden = !selected;
    if (!selected) {
      byId("selected-supplier").textContent = emptyMessage;
      byId("evidence-list").replaceChildren();
      return;
    }
    selected.row.classList.add("is-selected");
    selected.button.setAttribute("aria-pressed", "true");
    const total = supplier.record_count;
    byId("selected-supplier").textContent =
      supplier.supplier_key + " · " + count.format(total) + (total === 1 ? " publication" : " publications");
    byId("evidence-list").replaceChildren(...supplier.source_ids.map(publication));
  }

  for (const supplier of result.suppliers) {
    const row = element("tr");
    const cell = element("td");
    const button = element("button", supplier.supplier_key);
    button.type = "button";
    button.className = "supplier-button";
    button.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-controls", "evidence-list");
    button.addEventListener("click", () => selectSupplier(supplier));
    cell.append(button);
    row.append(cell, element("td", count.format(supplier.record_count)));
    rows.set(supplier.supplier_key, {row, button, supplier});
    byId("supplier-rows").append(row);
  }

  const search = byId("supplier-search");
  search.value = "";
  function filter() {
    const term = search.value.trim().toLowerCase();
    const matches = [];
    for (const [key, entry] of rows) {
      entry.row.hidden = !key.toLowerCase().includes(term);
      if (!entry.row.hidden) matches.push(entry);
    }
    const empty = byId("no-suppliers");
    empty.hidden = matches.length > 0;
    empty.textContent = rows.size ? "No supplier IDs match the filter." : "No eligible suppliers in this cohort.";
    if (!matches.includes(selected)) {
      selectSupplier(matches[0]?.supplier, empty.textContent);
    }
  }
  search.oninput = filter;
  search.disabled = rows.size === 0;
  filter();
}

let pending;
async function showDossier(id) {
  if (pending) pending.abort();
  const control = new AbortController();
  pending = control;
  const status = byId("load-status");
  const workspace = byId("workspace");
  workspace.hidden = true;
  status.hidden = false;
  status.textContent = "Loading buyer dossier…";
  const scope = base + "/" + id;
  try {
    const response = await fetch(scope, {cache: "no-store", signal: control.signal});
    if (!response.ok) throw new Error("Dossier unavailable");
    const dossier = await response.json();
    if (control.signal.aborted) return;
    render(dossier, scope);
    workspace.hidden = false;
    status.hidden = true;
  } catch {
    if (!control.signal.aborted) {
      status.textContent = "The buyer dossier could not be loaded. Reload to try again.";
    }
  }
}

async function load() {
  try {
    const response = await fetch(base, {cache: "no-store"});
    if (!response.ok) throw new Error("Dossier index unavailable");
    const index = await response.json();
    if (index.version !== "nima-buyer-dossier-index-v1" || ![1, 2].includes(index.entries.length)) {
      throw new Error("Invalid dossier index");
    }
    const choice = byId("dossier-choice");
    for (const entry of index.entries) {
      if (typeof entry.id !== "string" || !digestPattern.test(entry.id)) throw new Error("Invalid dossier");
      const option = element("option", entry.label);
      option.value = entry.id;
      choice.append(option);
    }
    choice.addEventListener("change", () => showDossier(choice.value));
    byId("dossier-picker").hidden = index.entries.length === 1;
    await showDossier(choice.value);
  } catch {
    byId("load-status").textContent = "The saved dossiers could not be loaded. Reload to try again.";
  }
}

load();
