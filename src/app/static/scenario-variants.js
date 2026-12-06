export function createVariantPanel(labels, formatNumber, fetchRequest) {
  const byId = id => document.getElementById(id);
  const panel = byId("variant-panel");
  const form = byId("variant-form");
  const save = form.querySelector("button");
  const nameInput = byId("variant-name");
  const chart = byId("variant-chart");
  const picker = byId("variant-sensitivity");
  const table = byId("variant-comparison");
  const status = byId("variant-status");
  const variants = new Map();
  let session;
  let applied;
  let proposedName;
  let chartRequest = 0;

  function node(tag, text) {
    const result = document.createElement(tag);
    result.textContent = text;
    return result;
  }

  function setApplied(data) {
    applied = data;
    save.disabled = !applied;
    status.textContent = applied ? labels.variantReady : labels.variantApplyFirst;
  }

  function setProcess(sessionId) {
    session = sessionId;
    variants.clear();
    proposedName = undefined;
    picker.replaceChildren();
    chartRequest += 1;
    chart.replaceChildren();
    panel.open = false;
    panel.hidden = false;
    nameInput.value = "";
    byId("variant-summary").hidden = true;
    setApplied(null);
  }

  function renderTable() {
    table.tHead?.remove();
    table.tBodies[0]?.remove();
    const head = table.createTHead().insertRow();
    for (const text of [labels.metric, ...variants.keys()]) {
      const heading = node("th", text);
      heading.scope = "col";
      head.append(heading);
    }
    const body = table.createTBody();
    const saving = "gross_labor_saving_rub_per_month";
    const fields = [
      ...Object.entries(labels.metrics).map(([key, title]) =>
        [title, data => `${formatNumber(data.to_be_metrics[key])} ${labels.metricUnits[key]}`]),
      [labels.monthly_volume, data => formatNumber(data.comparison_context.monthly_volume)],
      [labels.hourly_cost_rub, data => formatNumber(data.comparison_context.hourly_cost_rub)],
      [labels.savings[saving], data => formatNumber(data.delta[saving])],
    ];
    for (const [title, value] of fields) {
      const row = body.insertRow();
      const heading = node("th", title);
      heading.scope = "row";
      row.append(heading, ...Array.from(variants.values(), variant => node("td", value(variant.comparison))));
    }
  }

  async function renderChart() {
    const request = ++chartRequest;
    const variant = variants.get(picker.value);
    chart.textContent = labels.variantLoading;
    try {
      const response = await fetchRequest(`/api/processes/${session}/sensitivity`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(variant.scenario),
      });
      if (!response.ok) throw new Error("Sensitivity request failed");
      const data = await response.json();
      if (request !== chartRequest) return;
      const saving = "gross_labor_saving_rub_per_month";
      const maximum = Math.max(1, ...Object.values(data).flat().map(point => Math.abs(point[saving])));
      chart.replaceChildren(...Object.entries(data).map(([key, points]) => {
        const group = node("section", "");
        group.append(node("h3", labels[key]));
        const list = node("dl", "");
        for (const point of points) {
          const value = point[saving];
          const description = node("dd", `${formatNumber(value)} ${labels.metricUnits.monthly_labor_cost_rub}`);
          const bar = node("span", "");
          bar.className = "sensitivity-bar";
          bar.setAttribute("aria-hidden", "true");
          const fill = node("span", "");
          fill.style.setProperty("--sensitivity-width", `${Math.abs(value) / maximum * 50}%`);
          fill.dataset.direction = value < 0 ? "negative" : "positive";
          bar.append(fill);
          description.append(bar);
          list.append(node("dt", formatNumber(point.value)), description);
        }
        group.append(list);
        return group;
      }));
    } catch {
      if (request === chartRequest) chart.textContent = labels.variantFailed;
    }
  }

  function showVariant(name, data) {
    if (!variants.has(name)) picker.add(new Option(name, name));
    variants.set(name, structuredClone(data));
    picker.value = name;
    byId("variant-summary").hidden = false;
    renderTable();
    renderChart();
  }

  function setProposed(data) {
    if (!proposedName) {
      const base = data.scenario.name;
      proposedName = base;
      for (let suffix = 2; variants.has(proposedName); suffix++) proposedName = `${base} ${suffix}`;
    }
    showVariant(proposedName, data);
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!applied) return;
    const name = nameInput.value.trim();
    if (!name || variants.has(name)) {
      status.textContent = labels.variantDuplicate;
      nameInput.focus();
      return;
    }
    showVariant(name, applied);
    nameInput.value = "";
    status.textContent = labels.variantSaved;
  });
  picker.addEventListener("change", renderChart);
  return {setProcess, setApplied, setProposed};
}
