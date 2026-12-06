const reportStyle = `
  :root { font: 15px/1.45 system-ui, sans-serif; color: var(--ink); background: var(--paper); }
  body { max-width: 64rem; margin: 2rem auto; padding: 0 1rem; overflow-wrap: anywhere; }
  h1, h2, h3 { line-height: 1.2; }
  section { margin-block: 1.35rem; }
  .process-graph, .step-scores { padding-inline-start: 1.35rem; }
  .process-step, .step-scores > li, #kpi-cards article, .report-assumption { padding: .65rem 0; border-top: 1px solid var(--border); }
  .process-step, #kpi-cards article, .report-assumption { break-inside: avoid; }
  h2, h3 { break-after: avoid; }
  .step-facts > *, .time-block > * { margin-inline-end: .5rem; }
  .sticker { padding: .08rem .25rem; border: 1px solid var(--border); border-radius: var(--control-radius); }
  .source-fact { background: var(--soft); }
  .source-proposal, .source-assumption { background: var(--tint); }
  dt, summary { font-weight: 650; } dd { margin: 0 0 .45rem; }
  #kpi-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(12rem, 100%), 1fr)); gap: .75rem; }
  .time-bar, .timing-overlay { display: none; }
  a { color: var(--focus); }
  @page { margin: 15mm; }
  @media print { body { max-width: none; margin: 0; padding: 0; } }
`;

export function createProcessReport(labels, scenario, formatNumber) {
  const report = document.implementation.createHTMLDocument(labels.reportTitle);
  report.documentElement.lang = document.documentElement.lang;
  const add = (parent, tag, text) => {
    const node = report.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
  };
  const charset = report.createElement("meta");
  charset.setAttribute("charset", "utf-8");
  report.head.prepend(charset);
  const theme = getComputedStyle(document.documentElement);
  const colors = ["--ink", "--paper", "--border", "--soft", "--tint", "--focus", "--control-radius"];
  const tokens = colors.map(key => `${key}: ${theme.getPropertyValue(key).trim()};`).join(" ");
  add(report.head, "style", `:root { ${tokens} }\n${reportStyle}`);
  const main = add(report.body, "main", "");
  add(main, "h1", labels.reportTitle);
  add(main, "p", labels.reportNote);

  for (const id of ["graph-panel", "kpi-panel", "score-panel"]) {
    const source = document.getElementById(id);
    if (source.hidden) continue;
    const section = report.importNode(source, true);
    section.querySelectorAll("button, select, input, #model-panel, #score-baseline, #score-health, .score-filters, #score-filter-empty, #comparison-view-control, #report-export")
      .forEach(control => control.remove());
    for (const detail of section.querySelectorAll("details")) detail.open = true;
    for (const item of section.querySelectorAll("#step-scores > li")) item.hidden = false;
    for (const link of section.querySelectorAll("a[href]")) {
      if (!link.getAttribute("href").startsWith("#")) link.remove();
    }
    if (id === "score-panel" && section.querySelector("#score-results").hidden) {
      add(section, "p", labels.reportScoresMissing);
    }
    main.append(section);
  }

  const assumptions = add(main, "section", "");
  add(assumptions, "h2", labels.reportAssumptions);
  if (!scenario.step_overrides.length) add(assumptions, "p", labels.reportNoOverrides);
  if (scenario.note) add(assumptions, "p", scenario.note);
  const names = new Map(Array.from(document.querySelectorAll("#process-graph .process-step"),
    node => [node.dataset.stepId, node.querySelector("h3").textContent]));
  for (const override of scenario.step_overrides) {
    const article = add(assumptions, "article", "");
    article.className = "report-assumption";
    add(article, "h3", names.get(override.step_id));
    add(article, "p", `${labels.technology} · ${labels.technologies[override.technology]}`);
    add(article, "p", `${labels.rationale} · ${override.rationale}`);
    if (override.human_control) add(article, "p", `${labels.human_control} · ${override.human_control}`);
    for (const time of ["processing", "waiting"]) {
      const minutes = override[`${time}_min`];
      const factor = override[`${time}_factor`];
      if (minutes === undefined && factor === undefined) continue;
      const value = minutes === undefined ? `×${formatNumber(factor)}` : `${formatNumber(minutes)} ${labels.minutes}`;
      add(article, "p", `${labels[time]} · ${value}`);
      add(article, "p", override[`${time}_assumption`]);
    }
  }
  return report;
}
