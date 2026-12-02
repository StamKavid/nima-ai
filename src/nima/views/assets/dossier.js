"use strict";

const byId = (id) => document.getElementById(id);
const base = "/v1/buyer-dossier";
const count = new Intl.NumberFormat("en");
const statusLabel = (value) => value[0].toUpperCase() + value.slice(1).replaceAll("_", " ");
const pageKey = (row) => row.run_id + "/" + row.page_number;

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function render(dossier) {
  if (dossier.version !== "nima-buyer-dossier-v1") throw new Error("Unrecognized dossier");
  const report = dossier.readout;
  const result = report.metric.result;
  const pages = new Map(report.verified_pages.map((page) => [pageKey(page), page]));
  const originals = new Map(dossier.originals.map((original) => [original.sha256, original]));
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
    "Observation cutoff " + new Date(report.request.observation_cutoff).toLocaleString("en", {
      dateStyle: "medium", timeStyle: "short", timeZone: "UTC",
    }) + " UTC · " + captures + (captures === 1 ? " selected capture" : " selected captures");
  byId("fitness").textContent = statusLabel(dossier.assessment.assessment.status);
  byId("insight").textContent = statusLabel(dossier.insight_status);
  byId("freshness").textContent = statusLabel(report.quality.source_current);
  for (const [id, value] of [
    ["publications-count", result.buyer_records],
    ["resolved-count", result.resolved_records],
    ["unresolved-count", result.unresolved_records],
    ["suppliers-count", result.distinct_suppliers],
  ]) {
    byId(id).textContent = count.format(value);
  }

  function publication(sourceId) {
    const details = element("details");
    details.className = "publication";
    details.append(element("summary", sourceId));
    for (const row of witnesses.get(sourceId) || []) {
      const block = element("div");
      block.className = "witness";
      const fields = element("dl");
      fields.append(
        element("dt", "Observed at"), element("dd", row.observed_at),
        element("dt", "JSON pointer"), element("dd", row.json_pointer),
      );
      block.append(fields);
      const page = pages.get(pageKey(row));
      const digest = page?.raw_sha256;
      if (typeof digest === "string" && /^[a-f0-9]{64}$/.test(digest) && originals.has(digest)) {
        const link = element("a", "Download original page");
        link.href = base + "/originals/" + digest;
        block.append(link);
      }
      details.append(block);
    }
    return details;
  }

  let selected = null;
  const rows = new Map();
  function selectSupplier(supplier) {
    if (selected) {
      selected.row.classList.remove("is-selected");
      selected.button.setAttribute("aria-pressed", "false");
    }
    selected = rows.get(supplier.supplier_key);
    selected.row.classList.add("is-selected");
    selected.button.setAttribute("aria-pressed", "true");
    byId("selected-supplier").textContent = supplier.supplier_key;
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
    rows.set(supplier.supplier_key, {row, button});
    byId("supplier-rows").append(row);
  }

  const search = byId("supplier-search");
  function filter() {
    const term = search.value.trim().toLowerCase();
    let matches = 0;
    for (const [key, {row}] of rows) {
      row.hidden = !key.toLowerCase().includes(term);
      if (!row.hidden) matches += 1;
    }
    const empty = byId("no-suppliers");
    empty.hidden = matches > 0;
    empty.textContent = rows.size ? "No supplier IDs match the filter." : "No eligible suppliers in this cohort.";
  }
  search.addEventListener("input", filter);
  search.disabled = rows.size === 0;
  filter();
  if (rows.size) selectSupplier(result.suppliers[0]);
  else byId("selected-supplier").textContent = "No supplier evidence in this cohort.";
}

async function load() {
  try {
    const response = await fetch(base, {cache: "no-store"});
    if (!response.ok) throw new Error("Dossier unavailable");
    render(await response.json());
    byId("workspace").hidden = false;
    byId("load-status").hidden = true;
  } catch {
    byId("load-status").textContent = "The buyer dossier could not be loaded. Reload to try again.";
  }
}

load();
