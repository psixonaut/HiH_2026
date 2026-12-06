import {createModelPanel} from "./model-panel.js";
import {issueMarker, modelMarker} from "./markers.js";
import {createProcessReport} from "./report-export.js";
import {createVariantPanel} from "./scenario-variants.js";
import {createGraphDraft} from "./graph-draft.js";

const language = new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ru";
const locale = language === "en" ? "en-US" : "ru-RU";
const labels = await fetch(`/i18n/${language}.json`).then(response => response.json());
const methodUrl = language === "en" ? "/about?lang=en" : "/about";
document.documentElement.lang = language;
document.title = labels.appName;
for (const element of document.querySelectorAll("[data-label]")) {
  element.textContent = labels[element.dataset.label];
}

const byId = id => document.getElementById(id);
byId("about-link").href = methodUrl;
if (language === "en") {
  byId("language-link").href = "/";
  byId("score-source-language").textContent = labels.sourceLanguage;
  byId("score-source-language").hidden = false;
}
const localizedFetch = (path, options = {}) => fetch(path, {
  ...options, headers: {...options.headers, "X-Workbench-Language": language},
});
const form = byId("process-form");
const pasteForm = byId("paste-form");
const graph = byId("process-graph");
const graphControls = byId("graph-controls");
const previousStep = byId("previous-step");
const nextStep = byId("next-step");
const issues = byId("issues");
const scenarioEditor = byId("scenario-editor");
const scoreButton = byId("run-scoring");
const rulesButton = byId("run-rules");
const proposedScenarioButton = byId("open-proposed-scenario");
const modelPanel = createModelPanel(labels, locale, showStepEvidence);
const examplesPanel = byId("process-examples");
const examplesToggle = byId("toggle-examples");
const comparisonView = byId("comparison-view");
let activeProcess;
let currentScenario;
let openingProcess = false;
let metadataRequest = 0;
let scenarioRequest = 0;
let scenarioTimer;
const number = new Intl.NumberFormat(locale, {maximumFractionDigits: 2});
const percent = new Intl.NumberFormat(locale, {style: "percent", maximumFractionDigits: 2});
const plural = new Intl.PluralRules(locale);
const formatNumber = value => value == null ? labels.unavailable : number.format(value);
const stepsCount = count => labels.stepsCount[plural.select(count)].replace("{count}", number.format(count));
const variants = createVariantPanel(labels, formatNumber, localizedFetch);
const graphDraft = createGraphDraft(labels, localizedFetch, renderIssues);

function renderIssues(details, target = issues) {
  target.replaceChildren(...details.map(issue => {
    const item = element("li", issue.message);
    if (issue.path.length) {
      const [section, index] = issue.path;
      const heading = section === "steps" ? labels.validationStep : labels.validationOverride;
      const numbered = ["steps", "step_overrides"].includes(section) && Number.isInteger(index);
      const pointer = issue.path.map((part, position) => Number.isInteger(part)
        ? `[${part}]` : `${position ? "." : ""}${part}`).join("");
      const location = document.createElement("div");
      location.className = "issue-location";
      if (numbered) location.append(`${heading.replace("{number}", index + 1)} · `);
      location.append(element("code", pointer));
      item.prepend(location);
    }
    const hint = issue.code && labels.validationHints[issue.code];
    if (hint) {
      const recovery = element("p", hint);
      recovery.className = "issue-recovery";
      item.append(recovery);
    }
    return item;
  }));
  target.hidden = !details.length;
}

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

const glossaryNames = {...labels.metrics, ...labels.policies, ...labels.savings};
byId("glossary-terms").append(...Object.entries(labels.glossary).flatMap(([term, definition]) => [
  element("dt", glossaryNames[term]), element("dd", definition),
]));
byId("demo-guide-steps").append(...labels.demoSteps.map(text => {
  const item = document.createElement("li");
  const label = document.createElement("label");
  const done = document.createElement("input");
  done.type = "checkbox";
  label.append(done, element("span", text));
  item.append(label);
  return item;
}));

function updateGraphControls() {
  const limit = graph.scrollWidth - graph.clientWidth;
  graphControls.hidden = limit <= 1;
  graph.tabIndex = graphControls.hidden ? -1 : 0;
  previousStep.disabled = graph.scrollLeft <= 1;
  nextStep.disabled = graph.scrollLeft >= limit - 1;
}

function scrollGraph(direction) {
  const [first, second] = graph.children;
  if (!second) return;
  graph.scrollBy({left: direction * (second.offsetLeft - first.offsetLeft)});
  updateGraphControls();
}

previousStep.addEventListener("click", () => scrollGraph(-1));
nextStep.addEventListener("click", () => scrollGraph(1));
graph.addEventListener("scroll", updateGraphControls, {passive: true});
new ResizeObserver(updateGraphControls).observe(graph);
comparisonView.addEventListener("change", () => {
  const first = graph.firstElementChild;
  const anchor = Array.from(graph.children).find(step => step.offsetLeft - first.offsetLeft + step.offsetWidth > graph.scrollLeft);
  graph.dataset.comparisonView = comparisonView.value;
  if (anchor) graph.scrollTo({left: anchor.offsetLeft - first.offsetLeft, behavior: "instant"});
  updateGraphControls();
});

function renderProcess(process, toBe, {resetScroll = false} = {}) {
  const scrollLeft = resetScroll ? 0 : graph.scrollLeft;
  if (resetScroll) comparisonView.value = "side-by-side";
  byId("comparison-view-control").hidden = !toBe;
  graph.dataset.comparisonView = toBe ? comparisonView.value : "";
  const overrides = new Map(currentScenario?.step_overrides.map(item => [item.step_id, item.technology]));
  byId("process-name").textContent = process.name;
  byId("process-length").textContent = stepsCount(process.steps.length);
  byId("process-origin").hidden = !activeProcess.fromExample;
  byId("graph-panel").hidden = false;
  const description = byId("process-description");
  description.textContent = process.description ?? "";
  description.hidden = !process.description;
  graph.replaceChildren(...process.steps.map((step, index) => {
    const node = document.createElement("li");
    node.className = "process-step";
    node.dataset.stepId = step.step_id;
    node.dataset.policy = step.automation_policy;
    if (step.next_steps.length) {
      node.dataset.nextStep = step.next_steps[0];
    }

    const position = element("span", String(index + 1).padStart(2, "0"));
    position.className = "sticker step-position";
    position.setAttribute("aria-hidden", "true");
    const heading = element("h3", step.name);
    const header = document.createElement("div");
    header.className = "step-heading";
    header.append(position, heading);
    const source = `steps[${index}]`;
    const role = inputField("span", step.role, `${source}.role`);
    const action = inputField("span", labels.actionTypes[step.action_type], `${source}.action_type`);
    const errorRate = step.error_rate == null ? labels.unavailable : percent.format(step.error_rate);
    heading.title = [step.role, labels.actionTypes[step.action_type], labels.policies[step.automation_policy],
      `${labels.processing} ${formatNumber(step.processing_min)} ${labels.minutes}`,
      `${labels.waiting} ${formatNumber(step.waiting_min)} ${labels.minutes}`,
      `${labels.errorRate} ${errorRate}`, step.description].filter(Boolean).join("\n");
    const facts = document.createElement("p");
    facts.className = "step-facts";
    facts.append(role, action);
    const policy = inputField("span", labels.policies[step.automation_policy], `${source}.automation_policy`);
    policy.className = `sticker policy-${step.automation_policy}`;
    if (labels.glossary[step.automation_policy]) policy.title = labels.glossary[step.automation_policy];
    const error = inputField("span", `${labels.errorRate} ${errorRate}`, step.error_rate == null ? null : `${source}.error_rate`);
    const policyFacts = document.createElement("p");
    policyFacts.className = "step-facts";
    policyFacts.append(policy, error);
    const times = document.createElement("div");
    times.className = "step-times";
    times.append(stepTimes(labels.asIs, step, source));
    if (toBe) {
      const after = toBe.steps[index];
      const technology = overrides.get(step.step_id);
      const changed = step.processing_min !== after.processing_min || step.waiting_min !== after.waiting_min
        || Boolean(technology && technology !== "none");
      if (changed) {
        node.classList.add("step-changed");
        const status = element("strong", labels.stageChanged);
        status.className = "stage-changed-label";
        node.append(status);
      }
      times.append(stepTimes(labels.toBe, after, null, step));
      const scale = Math.max(step.processing_min + step.waiting_min, after.processing_min + after.waiting_min);
      if (scale > 0) {
        const overlay = document.createElement("div");
        overlay.className = "timing-overlay";
        overlay.setAttribute("aria-hidden", "true");
        overlay.append(stepTimeBar(step, scale), stepTimeBar(after, scale));
        times.append(overlay);
      }
    }
    node.append(header, facts);
    if (step.description) node.append(inputField("p", step.description, `${source}.description`));
    node.append(policyFacts, times);
    const flags = activeProcess.diagnostics.signals_by_step;
    const fields = Object.hasOwn(flags, step.step_id) ? flags[step.step_id] : [];
    if (fields.length) node.append(signalMarkers(fields, step));
    return node;
  }));
  graph.hidden = false;
  graph.scrollTo({left: scrollLeft, behavior: "instant"});
  updateGraphControls();
  applyEvidenceHighlights();
}

function inputField(tag, text, field) {
  const node = element(tag, text);
  if (field) {
    node.dataset.inputField = field;
    node.id = evidenceTarget(field);
    node.tabIndex = -1;
  }
  return node;
}

function evidenceTarget(field) {
  return field === "description" ? "process-description" : `input-${field}`;
}

function applyEvidenceHighlights() {
  let highlighted = false;
  for (const field of document.querySelectorAll("[data-input-field]")) {
    const cited = !field.hidden && activeProcess.evidenceFields.has(field.dataset.inputField);
    field.classList.toggle("evidence-highlight", cited);
    highlighted ||= cited;
  }
  byId("evidence-legend").hidden = !highlighted;
}

function diagnosticValue(field, value) {
  return field === "error_rate" ? percent.format(value) : `${formatNumber(value)} ${labels.minutes}`;
}

function signalText(signal, step) {
  const {criteria, shares_by_step} = activeProcess.diagnostics;
  const rule = Object.hasOwn(criteria, signal) ? criteria[signal] : null;
  if (!rule) return signal;
  const value = step && Object.hasOwn(step, rule.field) ? diagnosticValue(rule.field, step[rule.field]) : "";
  let text = `${labels.signalLabels[signal]} · ${value ? value + " " : ""}≥ ${diagnosticValue(rule.field, rule.minimum)}`;
  if (rule.share_basis) {
    const share = shares_by_step[step?.step_id]?.[signal];
    const observed = share == null ? "" : `${percent.format(share)} `;
    text += ` · ${observed}≥ ${percent.format(rule.share_minimum)} ${labels.signalShareLabels[rule.share_basis]}`;
  }
  return text;
}

function signalMarkers(signals, step) {
  const list = document.createElement("ul");
  list.className = "step-diagnostics";
  list.setAttribute("role", "list");
  for (const signal of signals) {
    const flag = issueMarker(signalText(signal, step), "li");
    flag.classList.add("diagnostic-flag");
    list.append(flag);
  }
  return list;
}

function renderDiagnostics(diagnostics) {
  const found = Object.keys(diagnostics.signals_by_step).length > 0;
  byId("diagnostics-status").textContent = found ? labels.signalsFound : labels.noSignificantProblems;
  byId("diagnostics-thresholds").replaceChildren(
    ...Object.keys(diagnostics.criteria).map(signal => element("li", signalText(signal))),
  );
  byId("diagnostics").hidden = false;
}

function stepTimeBar(step, scale = step.processing_min + step.waiting_min) {
  const bar = document.createElement("div");
  bar.className = "time-bar";
  bar.setAttribute("aria-hidden", "true");
  bar.hidden = step.processing_min === 0 && step.waiting_min === 0;
  if (scale > 0) bar.style.inlineSize = `${(step.processing_min + step.waiting_min) / scale * 100}%`;
  for (const time of ["processing", "waiting"]) {
    const value = document.createElement("span");
    value.className = `time-part time-${time}`;
    value.style.flexGrow = step[`${time}_min`];
    bar.append(value);
  }
  return bar;
}

function stepTimes(title, step, source, before) {
  const block = document.createElement("div");
  block.className = "time-block";
  const badge = element("span", source ? labels.factBadge : labels.assumptionBadge);
  badge.className = source ? "sticker source-fact" : "sticker source-assumption";
  block.append(element("strong", title), badge);
  for (const time of ["processing", "waiting"]) {
    const minutes = `${time}_min`;
    const label = inputField("span", `${labels[time]} ${formatNumber(step[minutes])} ${labels.minutes}`,
      source && `${source}.${minutes}`);
    label.className = `time-label time-label-${time}`;
    label.title = labels.glossary[time === "processing" ? "active_minutes" : "waiting_minutes"];
    const change = before ? step[minutes] - before[minutes] : 0;
    if (change) {
      const delta = element("span", `${change > 0 ? "+" : ""}${formatNumber(change)} ${labels.minutes}`);
      delta.className = "sticker stage-delta";
      label.append(" ", delta);
    }
    block.append(label);
  }
  block.append(stepTimeBar(step));
  return block;
}

const metricDeltas = {
  active_minutes: "active_saved_per_case_min",
  waiting_minutes: "waiting_saved_per_case_min",
  cycle_minutes: "cycle_saved_per_case_min",
  monthly_labor_hours: "monthly_labor_hours_saved",
  monthly_labor_cost_rub: "gross_labor_saving_rub_per_month",
};

function metricExpression(key, metrics, process, context) {
  const active = formatNumber(metrics.active_minutes);
  const waiting = formatNumber(metrics.waiting_minutes);
  switch (key) {
    case "active_minutes": return process.steps.map(step => formatNumber(step.processing_min)).join(" + ");
    case "waiting_minutes": return process.steps.map(step => formatNumber(step.waiting_min)).join(" + ");
    case "cycle_minutes": return `${active} + ${waiting}`;
    case "monthly_labor_hours": return `${formatNumber(context.monthly_volume)} × ${active} ÷ 60`;
    case "monthly_labor_cost_rub":
      return `${formatNumber(metrics.monthly_labor_hours)} × ${formatNumber(context.hourly_cost_rub)}`;
  }
}

function renderMetrics(before, after, delta, context, toBe) {
  const sameTimes = toBe?.steps.every((step, index) => {
    const original = activeProcess.as_is.steps[index];
    return step.processing_min === original.processing_min && step.waiting_min === original.waiting_min;
  });
  const scenarioHint = byId("kpi-scenario-hint");
  const isProposal = after && currentScenario?.scenario_id === "proposed-timing-variant";
  scenarioHint.hidden = Boolean(after && !sameTimes && !isProposal);
  byId("kpi-scenario-status").textContent = !after ? labels.kpiBeforeScenario
    : sameTimes ? labels.kpiUnchangedTimes : labels.kpiProposedTimes;
  const banner = byId("comparison-context");
  banner.hidden = !context?.active;
  if (context?.active) {
    banner.textContent = [
      labels.contextActive,
      `${labels.monthly_volume} — ${formatNumber(context.monthly_volume)}`,
      `${labels.hourly_cost_rub} — ${formatNumber(context.hourly_cost_rub)}`,
    ].join(" · ");
  }
  const definitions = [[labels.asIs, before, activeProcess.as_is]];
  if (after) definitions.push([labels.toBe, after, toBe]);
  byId("kpi-cards").replaceChildren(...Object.entries(labels.metrics).map(([key, title]) => {
    const unit = labels.metricUnits[key];
    const card = element("article", "");
    card.dataset.metric = key;
    const formula = document.createElement("details");
    formula.append(element("summary", labels.metricFormula), element("p", labels.metricRules[key]));
    const values = document.createElement("dl");
    for (const [name, metrics, process] of definitions) {
      const value = `${formatNumber(metrics[key])} ${unit}`;
      const expression = metricExpression(key, metrics, process, context ?? process);
      const entry = document.createElement("div");
      entry.append(element("dt", name), element("dd", value));
      values.append(entry);
      formula.append(element("p", `${name} · ${expression} ≈ ${value}`));
    }
    formula.append(element("small", labels.metricFormulaRounding));
    const heading = element("h3", title);
    if (labels.glossary[key]) heading.title = labels.glossary[key];
    card.append(heading, values);
    if (after) {
      const change = -delta[metricDeltas[key]];
      const sign = change === 0 ? "" : change < 0 ? "↓ " : "↑ +";
      card.append(element("p", `${labels.metricChange} · ${sign}${formatNumber(change || 0)} ${unit}`));
    }
    card.append(formula);
    return card;
  }));
  byId("savings").replaceChildren(...(delta ? Object.entries(labels.savings).map(([key, title]) => {
    const pair = document.createElement("div");
    const term = element("dt", title);
    if (labels.glossary[key]) term.title = labels.glossary[key];
    pair.append(term, element("dd", formatNumber(delta[key])));
    return pair;
  }) : []));
  byId("savings").hidden = !delta;
  byId("kpi-panel").hidden = false;
}

function openProcessFile(file) {
  return openProcess(() => file.arrayBuffer(), {csv: file.name.toLowerCase().endsWith(".csv")});
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const file = byId("process-file").files[0];
  if (!file) return;

  await openProcessFile(file);
});

pasteForm.addEventListener("submit", event => {
  event.preventDefault();
  openProcess(() => byId("process-json").value);
});

form.addEventListener("dragover", event => {
  if (!event.dataTransfer.types.includes("Files")) return;
  event.preventDefault();
  if (!openingProcess && !scenarioEditor.inert && !activeProcess?.savingChoice) form.classList.add("drop-active");
});
form.addEventListener("dragleave", event => {
  if (!form.contains(event.relatedTarget)) form.classList.remove("drop-active");
});
form.addEventListener("drop", event => {
  if (!event.dataTransfer.types.includes("Files")) return;
  event.preventDefault();
  form.classList.remove("drop-active");
  if (openingProcess || scenarioEditor.inert || activeProcess?.savingChoice) return;
  const [file] = event.dataTransfer.files;
  if (event.dataTransfer.files.length !== 1) {
    renderIssues([{path: [], message: labels.dropOneProcess}]);
    byId("upload-status").textContent = "";
    return;
  }
  openProcessFile(file);
});

byId("start-over").addEventListener("click", () => {
  form.reset();
  pasteForm.reset();
  location.reload();
});
byId("export-steps").addEventListener("click", () => {
  const link = document.createElement("a");
  link.href = `/api/processes/${activeProcess.session_id}/steps.csv`;
  link.download = "process-steps.csv";
  link.click();
});

function showExamples(visible) {
  examplesPanel.hidden = !visible;
  examplesToggle.setAttribute("aria-expanded", String(visible));
  examplesToggle.textContent = visible ? labels.hideExamples : labels.showExamples;
}

examplesToggle.addEventListener("click", () => showExamples(examplesPanel.hidden));
byId("invalid-example").addEventListener("click", () =>
  openProcess(() => '{\n  "steps": [\n}', {validationDemo: true}));

async function loadExamples() {
  const status = byId("examples-status");
  try {
    const response = await localizedFetch("/api/processes/examples");
    if (!response.ok) throw new Error();
    const examples = await response.json();
    byId("example-list").replaceChildren(...examples.map(example => {
      const row = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.className = "example-button";
      button.dataset.processControl = "";
      button.dataset.exampleId = example.process_id;
      button.disabled = openingProcess || scenarioEditor.inert;
      const ticket = element("span", example.process_id);
      ticket.className = "sticker example-ticket";
      const name = element("strong", example.name);
      const count = element("span", stepsCount(example.steps.length));
      count.className = "example-count";
      const action = element("span", labels.openExample);
      action.className = "example-action";
      button.append(ticket, name, count, action);
      button.addEventListener("click", () => openProcess(() => JSON.stringify(example), {fromExample: true}));
      row.append(button);
      return row;
    }));
    status.hidden = true;
  } catch {
    status.textContent = labels.examplesFailed;
  }
}

async function openProcess(readBody, {fromExample = false, validationDemo = false, csv = false} = {}) {
  if (openingProcess || scenarioEditor.inert || activeProcess?.savingChoice) return;
  openingProcess = true;
  const status = byId("upload-status");
  renderIssues([]);
  setProcessControlsDisabled(true);
  status.textContent = labels.uploading;
  try {
    const response = await localizedFetch(csv ? "/api/processes/csv" : "/api/processes", {
      method: "POST",
      headers: {"Content-Type": csv ? "text/csv" : "application/json"},
      body: await readBody(),
    });
    const data = await response.json();
    if (!response.ok) {
      renderIssues(data.issues ?? []);
      status.textContent = validationDemo && response.status === 422 ? labels.invalidExampleRejected : labels.uploadFailed;
      return;
    }
    activeProcess = {...data, fromExample, evidenceFields: new Set()};
    variants.setProcess(data.session_id);
    graphDraft.setSource(data.as_is);
    clearTimeout(scenarioTimer);
    scenarioRequest += 1;
    renderProcess(data.as_is, null, {resetScroll: true});
    renderMetrics(data.as_is_metrics);
    renderDiagnostics(data.diagnostics);
    byId("process-nav").hidden = false;
    byId("score-status").textContent = "";
    modelPanel.setProcess(data.as_is.steps);
    byId("score-results").hidden = true;
    byId("step-scores").replaceChildren();
    setScoringDisabled(false);
    byId("score-panel").hidden = false;
    renderScoringMetadata({});
    loadScoringMetadata(activeProcess, true);
    currentScenario = emptyScenario();
    byId("export-scenario").hidden = true;
    byId("scenario-import").reset();
    byId("live-scenario").checked = true;
    byId("scenario-status").textContent = "";
    renderIssues([], byId("scenario-issues"));
    renderScenarioEditor();
    byId("scenario-panel").hidden = false;
    form.reset();
    pasteForm.reset();
    byId("paste-process").open = false;
    byId("start-over").hidden = false;
    byId("export-steps").hidden = false;
    showExamples(false);
    examplesToggle.hidden = false;
    status.textContent = labels.uploaded;
    byId("process-name").focus();
  } catch {
    status.textContent = labels.uploadFailed;
  } finally {
    openingProcess = false;
    setProcessControlsDisabled(false);
  }
}

function setProcessControlsDisabled(disabled) {
  for (const button of document.querySelectorAll("[data-process-control], #scenario-panel button")) {
    button.disabled = disabled;
  }
}

function setScoringDisabled(disabled) {
  scoreButton.disabled = disabled;
  rulesButton.disabled = disabled;
}

scoreButton.addEventListener("click", () => runScoring("auto"));
rulesButton.addEventListener("click", () => runScoring("rules_only"));

async function runScoring(mode) {
  const process = activeProcess;
  const status = byId("score-status");
  setScoringDisabled(true);
  byId("score-results").hidden = true;
  process.scoreReport = null;
  modelPanel.setReport("pending");
  process.evidenceFields.clear();
  applyEvidenceHighlights();
  status.textContent = mode === "rules_only" ? labels.scoringRunningRules
    : rulesButton.hidden ? labels.scoringRunning : labels.scoringRunningModels;
  try {
    const response = await localizedFetch("/api/score", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({session_id: process.session_id, mode}),
    });
    const data = await response.json();
    if (activeProcess !== process) return;
    if (!response.ok) {
      status.textContent = typeof data.detail === "string" ? data.detail : labels.scoringFailed;
      modelPanel.setReport("failed");
      return;
    }
    if (data.backend === "unconfigured") {
      status.textContent = labels.scoringUnconfigured;
      modelPanel.setReport("unconfigured");
      return;
    }
    byId("mock-notice").hidden = data.backend !== "development_mock";
    process.scoreReport = data;
    modelPanel.setReport("ready", data);
    process.evidenceFields = new Set(data.steps.flatMap(step => step.verified_evidence.map(citation => citation.field)));
    applyEvidenceHighlights();
    renderScores(process.as_is.steps, data);
    updateProposedScenario(data.proposed_variant);
    if (data.proposed_variant) {
      const draft = editedScenario();
      const editorIsEmpty = byId("export-scenario").hidden && !draft.step_overrides.length
        && !Object.keys(draft.comparison_context).length;
      if (editorIsEmpty || currentScenario === process.openedProposal) openProposedScenario();
    } else {
      for (const step of data.steps) {
        if (step.needs_user_decision) copySuggestion(step, {provisional: true});
      }
    }
    const modelSteps = data.steps.filter(step => step.source === "models").length;
    status.textContent = data.backend === "development_mock" ? labels.scoringReady
      : modelSteps === 0 ? labels.scoringReadyRules
      : labels.scoringReadyModels.replace("{models}", formatNumber(modelSteps))
        .replace("{rules}", formatNumber(data.steps.length - modelSteps));
  } catch {
    if (activeProcess === process) {
      status.textContent = labels.scoringFailed;
      modelPanel.setReport("failed");
    }
  } finally {
    if (activeProcess === process) {
      setScoringDisabled(false);
      loadScoringMetadata(process, false);
    }
  }
}

async function loadScoringMetadata(process, showEmptyStatus) {
  const request = ++metadataRequest;
  try {
    const response = await localizedFetch("/api/score/status");
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (activeProcess !== process || request !== metadataRequest) return;
    renderScoringMetadata(data);
    if (showEmptyStatus && data.backend === "unconfigured" && !scoreButton.disabled) {
      byId("score-status").textContent = labels.scoringUnconfigured;
      modelPanel.setReport("unconfigured");
    }
  } catch {
    if (activeProcess === process && request === metadataRequest) {
      byId("score-health-empty").textContent = labels.scoringHealthFailed;
    }
  }
}

function renderScoringMetadata({backend, has_rules_fallback, model_status, baseline}) {
  rulesButton.hidden = backend !== "configured" || !has_rules_fallback;
  const mock = backend === "development_mock";
  byId("mock-notice").hidden = !mock;
  byId("score-health").querySelector("summary").textContent = mock ? labels.simulatedHealth : labels.modelHealth;
  const roles = byId("score-health-roles");
  roles.replaceChildren(...Object.entries(model_status ?? {}).map(([role, status]) => {
    const item = document.createElement("li");
    const state = labels.modelStates[status.state];
    item.append(modelMarker(role, labels),
      status.state === "unavailable" ? issueMarker(state) : element("span", state));
    const details = [status.model_name, status.detail].filter(Boolean).join(" · ");
    if (details) item.append(element("span", details));
    return item;
  }));
  roles.hidden = !model_status;
  byId("score-health-empty").hidden = Boolean(model_status);
  byId("score-health-empty").textContent = labels.scoringDataMissing;
  byId("score-baseline").querySelector("summary").textContent = mock ? labels.baselineMockTitle : labels.baselineTitle;
  byId("score-baseline-empty").hidden = Boolean(baseline);
  byId("score-baseline-content").hidden = !baseline;
  if (!baseline) return;
  const changed = new Intl.DateTimeFormat(locale, {dateStyle: "medium", timeZone: "UTC"});
  byId("score-baseline-date").textContent = labels.baselineDate.replace("{date}", changed.format(new Date(baseline.last_changed)));
  const serviceRule = byId("score-baseline-service");
  serviceRule.hidden = !baseline.already_automated_roles.length;
  serviceRule.textContent = labels.baselineService
    .replace("{roles}", baseline.already_automated_roles.join(", "))
    .replace("{minutes}", formatNumber(baseline.max_processing_min));
  const table = byId("score-baseline-table");
  table.replaceChildren();
  const header = table.createTHead().insertRow();
  for (const text of [labels.actionType, labels.baselineScore, labels.technology]) {
    const cell = element("th", text);
    cell.scope = "col";
    header.append(cell);
  }
  const body = table.createTBody();
  for (const [action, entry] of Object.entries(baseline.by_action_type)) {
    const name = element("th", labels.actionTypes[action] ?? action);
    name.scope = "row";
    body.insertRow().append(name, element("td", formatNumber(entry.score)),
      element("td", labels.technologies[entry.recommended_technology]));
  }
}

function renderScores(steps, report, openStep = null) {
  byId("step-scores").replaceChildren(...report.steps.map((score, index) => {
    const item = document.createElement("li");
    item.dataset.policy = steps[index].automation_policy;
    item.dataset.stepId = score.step_id;
    item.dataset.signals = score.signals.length ? "yes" : "no";
    const details = document.createElement("details");
    details.open = openStep === score.step_id;
    const summary = element("summary", `${steps[index].name} · ${formatNumber(score.final_score)}`);
    const badge = element("span", labels.verdictNames?.[score.verdict] ?? score.verdict_label);
    badge.className = "sticker score-verdict";
    badge.dataset.verdict = score.verdict;
    summary.append(badge);
    if (score.already_automated_note) {
      const note = element("span", labels.alreadyAutomated ?? score.already_automated_note);
      note.className = "score-automation-note";
      summary.append(note);
    }
    details.append(summary);
    const provenance = element("p", labels.scoreResolution[score.resolved_by]);
    provenance.className = "score-provenance";
    const resolvingRoles = {
      consensus: ["scorer_1", "scorer_2"], arbiter: ["arbiter"], rules_fallback: ["baseline"],
    }[score.resolved_by];
    for (const role of resolvingRoles) provenance.append(" ", modelMarker(role, labels));
    details.append(provenance);
    if (score.needs_human_review) {
      const notice = document.createElement("p");
      notice.className = "review-notice";
      notice.append(issueMarker(`${labels.scoreReview}. ${score.review_reason}`));
      details.append(notice);
    }
    details.append(scoreFields([
      [labels.scoreFinding, score.finding],
      [labels.rawScore, formatNumber(score.score)],
      [labels.finalScore, `${formatNumber(score.final_score)} · ${labels.scoreScale}`],
      [labels.scoreBaseline, formatNumber(score.rules_baseline)],
    ]));
    const technology = score.recommended_technology;
    const rationaleLabel = {
      manual: labels.scoreKeepReason, none: labels.scoreKeepReason, rules_api: labels.scoreRulesReason,
    }[technology] ?? labels.rationale;
    const proposal = document.createElement("div");
    proposal.className = "score-proposal";
    const proposalBadge = element("span", labels.proposalBadge);
    proposalBadge.className = "sticker source-proposal";
    proposal.append(proposalBadge, scoreFields([
      [labels.technology, labels.technologies[score.recommended_technology]],
      [rationaleLabel, score.rationale],
      [labels.scoreLimitation, score.limitation],
      [labels.human_control, score.human_control],
      [labels.classicMLWhy, score.why_not_simpler],
      [labels.classicMLCost, score.classic_ml_cost_note],
      [labels.technologyAdjusted, score.technology_adjustment],
    ]));
    details.append(proposal);
    if (score.needs_user_decision || score.human_decision) {
      const notice = element("p", score.needs_user_decision ? labels.decisionProvisional : labels.decisionAccepted);
      if (score.human_decision) notice.append(" ", modelMarker(score.human_decision, labels));
      notice.className = "decision-status";
      details.append(notice, renderTechnologyOptions(score, report.decision_revision));
    }
    if (score.classic_ml_cost_note) details.append(element("p", labels.classicMLDataAssumption));
    if (score.suggested_ai_tool) {
      details.append(scoreFields([[
        labels.toolHypothesis,
        [score.tool_suggestion_name, score.suggested_ai_tool.reason,
          labels.toolSuggestionSources[score.tool_suggestion_source], score.tool_suggestion_disclaimer].join(" · "),
      ]]));
    }
    if (score.constraint_applied) details.append(element("p", labels.scoreConstraint));
    if (score.fallback_reason) details.append(element("p", score.fallback_reason));
    details.append(renderScoreData(steps[index], score));
    const risks = renderRiskChecks(steps[index]);
    if (risks) details.append(risks);
    const showVotes = element("button", labels.modelPanelShowStep);
    showVotes.type = "button";
    showVotes.className = "secondary-button";
    showVotes.addEventListener("click", () => modelPanel.selectStep(score.step_id));
    details.append(showVotes);
    const useSuggestion = element("button", labels.useSuggestion);
    useSuggestion.type = "button";
    useSuggestion.className = "secondary-button";
    useSuggestion.addEventListener("click", () => copySuggestion(score));
    details.append(useSuggestion);
    item.append(details);
    return item;
  }));
  if (!openStep) {
    byId("score-filter-policy").value = "";
    byId("score-filter-problem").value = "";
  }
  filterScores();
  byId("score-results").hidden = false;
}

function renderRiskChecks(step) {
  const signals = Object.hasOwn(activeProcess.diagnostics.signals_by_step, step.step_id)
    ? activeProcess.diagnostics.signals_by_step[step.step_id] : [];
  const checks = signals.filter(signal => Object.hasOwn(labels.riskChecks, signal))
    .map(signal => [labels.signalLabels[signal], labels.riskChecks[signal]]);
  if (step.automation_policy === "human_review") {
    checks.push([labels.policies.human_review, labels.riskChecks.human_review]);
  }
  if (!checks.length) return null;
  const section = document.createElement("details");
  section.className = "risk-checks";
  const list = document.createElement("ul");
  for (const [heading, text] of checks) {
    const item = document.createElement("li");
    item.append(element("strong", heading), " · ", text);
    list.append(item);
  }
  section.append(element("summary", labels.riskTitle), list);
  return section;
}

function renderTechnologyOptions(score, revision) {
  const section = document.createElement("section");
  section.className = "technology-alternatives";
  section.append(element("h3", labels.technologyAlternatives));
  const options = document.createElement("ul");
  for (const option of score.technology_options) {
    const item = document.createElement("li");
    const source = document.createElement("p");
    source.append(modelMarker(option.scorer, labels));
    item.append(
      element("strong", labels.technologies[option.technology]),
      source,
      element("p", option.reason),
    );
    if (option.human_control) item.append(element("p", `${labels.human_control} · ${option.human_control}`));
    const evidence = document.createElement("ul");
    evidence.append(...option.verified_evidence.map(citation => element("li", `${citation.field} · «${citation.quote}»`)));
    item.append(evidence);
    const selected = score.human_decision === option.scorer;
    const button = element("button", selected ? labels.decisionSelected : labels.decisionChoose);
    button.type = "button";
    button.className = "secondary-button";
    button.setAttribute("aria-label", `${button.textContent} · ${labels.technologies[option.technology]}`);
    button.disabled = selected;
    button.dataset.technologyChoice = "";
    button.addEventListener("click", () => chooseTechnology(score, option, revision));
    item.append(button);
    options.append(item);
  }
  section.append(options);
  return section;
}

async function chooseTechnology(score, option, revision) {
  const process = activeProcess;
  const report = process.scoreReport;
  if (process.savingChoice || scenarioEditor.inert || openingProcess) return;
  const status = byId("score-status");
  process.savingChoice = true;
  setScoringDisabled(true);
  setProcessControlsDisabled(true);
  const buttons = [...document.querySelectorAll("[data-technology-choice]:enabled")];
  for (const button of buttons) button.disabled = true;
  status.textContent = labels.decisionSaving;
  try {
    const response = await localizedFetch("/api/score/choice", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({session_id: process.session_id, revision, step_id: score.step_id, scorer: option.scorer}),
    });
    const {proposed_variant, ...selected} = await response.json();
    if (activeProcess !== process || process.scoreReport !== report) return;
    if (!response.ok) {
      status.textContent = typeof selected.detail === "string" ? selected.detail : labels.decisionFailed;
      return;
    }
    report.steps = report.steps.map(step => step.step_id === selected.step_id ? selected : step);
    modelPanel.setReport("ready", report);
    process.evidenceFields = new Set(report.steps.flatMap(step => step.verified_evidence.map(citation => citation.field)));
    applyEvidenceHighlights();
    renderScores(process.as_is.steps, report, selected.step_id);
    updateProposedScenario(proposed_variant);
    status.textContent = labels.decisionAccepted;
    if (proposed_variant && currentScenario === process.openedProposal) {
      showProposedScenario(proposed_variant);
    } else if (currentScenario?.scenario_id !== "proposed-timing-variant") {
      copySuggestion(selected);
    }
  } catch {
    if (activeProcess === process) status.textContent = labels.decisionFailed;
  } finally {
    process.savingChoice = false;
    if (activeProcess === process) {
      setScoringDisabled(false);
      setProcessControlsDisabled(false);
      for (const button of buttons) button.disabled = false;
    }
  }
}

function renderScoreData(step, score) {
  const data = document.createElement("details");
  data.className = "score-data";
  data.open = true;
  data.append(element("summary", labels.scoreDataTitle));
  if (score.signals.length) {
    data.append(element("h4", labels.scoreSignals), signalMarkers(score.signals, step));
  }
  const evidence = document.createElement("ul");
  evidence.append(...score.verified_evidence.map(citation => {
    const line = element("li", `${citation.field} · «${citation.quote}»`);
    const target = evidenceTarget(citation.field);
    if (byId(target) && !byId(target).hidden) {
      const link = element("a", labels.evidenceLink);
      link.href = `#${encodeURIComponent(target)}`;
      line.append(" ", link);
    }
    return line;
  }));
  const method = element("a", labels.scoreMethodLink);
  method.href = methodUrl;
  method.target = "_blank";
  method.rel = "noopener";
  data.append(element("p", labels.scoreEvidence), evidence,
    scoreFields([[labels.scoreEffect, score.effect_hypothesis]]), method);
  return data;
}

function showStepEvidence(stepId) {
  const item = Array.from(byId("step-scores").children).find(card => card.dataset.stepId === stepId);
  if (!item) return;
  if (item.hidden) {
    scorePolicy.value = scoreProblem.value = "";
    filterScores();
  }
  item.firstElementChild.open = true;
  const data = item.querySelector(".score-data");
  data.open = true;
  data.querySelector("summary").focus();
}

const scorePolicy = byId("score-filter-policy");
const scoreProblem = byId("score-filter-problem");
scorePolicy.add(new Option(labels.scoreFilterAll, ""));
for (const [policy, text] of Object.entries(labels.policies)) scorePolicy.add(new Option(text, policy));
for (const [key, text] of [["", labels.scoreFilterAll], ["yes", labels.scoreFilterSignals], ["no", labels.scoreFilterNoSignals]]) {
  scoreProblem.add(new Option(text, key));
}
scorePolicy.addEventListener("change", filterScores);
scoreProblem.addEventListener("change", filterScores);

function filterScores() {
  let visible = false;
  for (const item of byId("step-scores").children) {
    item.hidden = Boolean((scorePolicy.value && item.dataset.policy !== scorePolicy.value)
      || (scoreProblem.value && item.dataset.signals !== scoreProblem.value));
    visible ||= !item.hidden;
  }
  byId("score-filter-empty").hidden = visible;
}

function scoreFields(pairs) {
  const list = document.createElement("dl");
  for (const [title, value] of pairs) {
    if (value) list.append(element("dt", title), element("dd", value));
  }
  return list;
}

function copySuggestion(score, {provisional = false} = {}) {
  if (openingProcess || scenarioEditor.inert) return;
  const group = Array.from(byId("step-overrides").children).find(item => item.dataset.stepId === score.step_id);
  const technology = group.querySelector("[name=technology]");
  const rationale = group.querySelector("[name=rationale]");
  if (provisional && (technology.value || rationale.value)) return;
  technology.value = score.recommended_technology;
  rationale.value = score.rationale;
  let control = group.querySelector("[name=human_control]");
  if (!control && score.human_control) {
    control = document.createElement("textarea");
    control.rows = 2;
    rationale.closest("label").after(field("human_control", control));
  }
  if (control) control.value = score.human_control ?? "";
  const previous = group.querySelector(".decision-status");
  previous?.remove();
  if (score.needs_user_decision) {
    const notice = element("p", labels.decisionProvisional);
    notice.className = "decision-status";
    group.querySelector(".override-controls").prepend(notice);
  }
  if (provisional) return;
  group.open = true;
  byId("scenario-status").textContent = labels.suggestionCopied;
  technology.focus();
}

function emptyScenario() {
  return {
    scenario_id: "user-scenario",
    process_id: activeProcess.as_is.process_id,
    name: labels.scenarioName,
    step_overrides: [],
  };
}

function updateProposedScenario(proposal) {
  activeProcess.scoreReport.proposed_variant = proposal;
  byId("score-proposal").hidden = false;
  byId("score-proposal-status").textContent = proposal ? labels.proposedVariantReady : labels.proposedVariantNone;
  proposedScenarioButton.hidden = !proposal;
  if (proposal) variants.setProposed(proposal);
}

function openProposedScenario() {
  const proposal = activeProcess?.scoreReport?.proposed_variant;
  if (!proposal || openingProcess || scenarioEditor.inert || activeProcess.savingChoice) return;
  showProposedScenario(proposal);
}

function showProposedScenario(proposal) {
  clearTimeout(scenarioTimer);
  scenarioRequest += 1;
  renderIssues([], byId("scenario-issues"));
  showScenarioComparison(proposal);
  activeProcess.openedProposal = proposal.scenario;
  renderScenarioEditor();
  byId("scenario-status").textContent = labels.proposedVariantPreview;
}

proposedScenarioButton.addEventListener("click", () => {
  openProposedScenario();
  byId("scenario-panel").scrollIntoView();
});

function field(name, control) {
  control.name = name;
  const label = document.createElement("label");
  label.append(labels[name], control);
  return label;
}

function showSavedTechnology(group, technology) {
  const heading = group.querySelector("summary");
  heading.querySelector(".selected-technology")?.remove();
  if (!technology) return;
  const selected = element("span", labels.technologies[technology]);
  selected.className = "selected-technology";
  heading.append(selected);
}

function renderScenarioEditor() {
  for (const name of ["monthly_volume", "hourly_cost_rub"]) {
    const input = scenarioEditor.elements[name];
    input.value = currentScenario.comparison_context?.[name] ?? "";
    input.placeholder = formatNumber(activeProcess.as_is[name]);
  }
  const overrides = new Map(currentScenario.step_overrides.map(item => [item.step_id, item]));
  byId("step-overrides").replaceChildren(...activeProcess.as_is.steps.map(step => {
    const item = overrides.get(step.step_id) ?? {};
    const group = document.createElement("details");
    group.dataset.stepId = step.step_id;
    const heading = document.createElement("summary");
    heading.textContent = step.name;
    group.append(heading);
    showSavedTechnology(group, item.technology);
    const controls = document.createElement("div");
    controls.className = "override-controls";
    const report = activeProcess.scoreReport?.steps.find(score => score.step_id === step.step_id);
    if (report?.needs_user_decision && item.technology === report.recommended_technology && item.rationale === report.rationale) {
      const notice = element("p", labels.decisionProvisional);
      notice.className = "decision-status";
      controls.append(notice);
    }
    const policy = document.createElement("p");
    policy.textContent = labels.policies[step.automation_policy];
    const technology = document.createElement("select");
    for (const [value, text] of Object.entries(labels.technologies)) {
      technology.add(new Option(text, value));
    }
    technology.value = item.technology ?? "";
    controls.append(policy, field("technology", technology));
    for (const name of ["rationale", "human_control"]) {
      if (name === "human_control" && step.automation_policy !== "human_review" && !item.human_control) continue;
      const input = document.createElement("textarea");
      input.rows = 2;
      input.value = item[name] ?? "";
      controls.append(field(name, input));
    }
    for (const time of ["processing", "waiting"]) {
      controls.append(timeControls(time, step, item));
    }
    const reset = element("button", labels.resetScenarioStep);
    reset.className = "secondary-button";
    reset.type = "button";
    reset.addEventListener("click", () => {
      for (const control of controls.querySelectorAll("select, textarea")) {
        control.value = "";
        if (control.matches("[data-time] select")) control.dispatchEvent(new Event("change"));
      }
      controls.querySelector(".decision-status")?.remove();
      queueScenario();
    });
    controls.append(reset);
    group.append(controls);
    return group;
  }));
}

function timeControls(time, step, override) {
  const group = document.createElement("fieldset");
  group.dataset.time = time;
  const minutes = `${time}_min`;
  const factor = `${time}_factor`;
  const mode = document.createElement("select");
  mode.add(new Option(labels.timeUnchanged, ""));
  mode.add(new Option(labels.timeDirect, minutes));
  mode.add(new Option(labels.timeFactor, factor));
  mode.value = minutes in override ? minutes : factor in override ? factor : "";

  const value = document.createElement("input");
  value.type = "number";
  value.min = "0";
  value.step = "any";
  value.value = override[mode.value] ?? "";
  const slider = document.createElement("input");
  slider.type = "range";
  slider.min = "0";
  slider.step = "0.01";
  const assumption = document.createElement("textarea");
  assumption.rows = 2;
  assumption.value = override[`${time}_assumption`] ?? "";
  function syncSlider() {
    const reference = mode.value === factor ? 1 : step[minutes];
    slider.max = Math.max(2 * reference, value.valueAsNumber || 0, 1);
    slider.value = Number.isFinite(value.valueAsNumber) ? value.value : reference;
  }
  function updateTimeControls() {
    value.disabled = slider.disabled = assumption.disabled = !mode.value;
    value.required = assumption.required = Boolean(mode.value);
    syncSlider();
  }
  mode.addEventListener("change", () => {
    value.value = "";
    updateTimeControls();
  });
  value.addEventListener("input", syncSlider);
  slider.addEventListener("input", () => { value.value = slider.value; });
  updateTimeControls();

  const assumptionLabel = field(`${time}_assumption`, assumption);
  if (time === "waiting" && step.automation_policy === "manual_only") {
    assumptionLabel.firstChild.textContent = labels.manualWaitingAssumption;
  }
  group.append(
    element("legend", `${labels[time]} · ${formatNumber(step[minutes])} ${labels.minutes}`),
    field(`${time}Mode`, mode),
    field("timeValue", value),
    field("timeSlider", slider),
    assumptionLabel,
  );
  return group;
}

function editedScenario() {
  const edits = [];
  for (const group of byId("step-overrides").children) {
    const step_id = group.dataset.stepId;
    const technology = group.querySelector("[name=technology]").value;
    const edit = {};
    if (technology) edit.technology = technology;
    for (const name of ["rationale", "human_control"]) {
      const control = group.querySelector(`[name=${name}]`);
      if (control?.value) edit[name] = control.value;
    }
    for (const timeGroup of group.querySelectorAll("[data-time]")) {
      const time = timeGroup.dataset.time;
      const mode = timeGroup.querySelector("select").value;
      if (!mode) continue;
      edit[mode] = timeGroup.querySelector("input").valueAsNumber;
      const assumption = timeGroup.querySelector("textarea").value;
      if (assumption) edit[`${time}_assumption`] = assumption;
    }
    if (Object.keys(edit).length) edits.push({step_id, ...edit});
  }
  const comparison_context = {};
  for (const name of ["monthly_volume", "hourly_cost_rub"]) {
    const input = scenarioEditor.elements[name];
    if (input.value !== "") comparison_context[name] = input.valueAsNumber;
  }
  return {...currentScenario, comparison_context, step_overrides: edits};
}

function queueScenario() {
  clearTimeout(scenarioTimer);
  scenarioRequest += 1;
  if (!activeProcess || scenarioEditor.inert) return;
  activeProcess.openedProposal = null;
  const live = byId("live-scenario").checked;
  byId("scenario-status").textContent = live ? labels.scenarioDraft : labels.scenarioManualDraft;
  if (!live) return;
  scenarioTimer = setTimeout(() => {
    const draft = editedScenario();
    if (scenarioEditor.querySelector(":invalid") || draft.step_overrides.some(edit => !edit.technology || !edit.rationale?.trim())) return;
    renderIssues([], byId("scenario-issues"));
    submitScenario(JSON.stringify(draft), "scenario", true);
  }, 400);
}

async function submitScenario(body, action = "scenario", live = false) {
  if (openingProcess || scenarioEditor.inert || activeProcess?.savingChoice) return;
  clearTimeout(scenarioTimer);
  const request = ++scenarioRequest;
  const sessionId = activeProcess.session_id;
  const status = byId("scenario-status");
  const errorList = byId("scenario-issues");
  renderIssues([], errorList);
  status.textContent = labels.scenarioCalculating;
  if (!live) {
    scenarioEditor.inert = true;
    setProcessControlsDisabled(true);
  }
  try {
    const response = await localizedFetch(`/api/processes/${sessionId}/${action}`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body,
    });
    const data = await response.json();
    if (activeProcess.session_id !== sessionId || request !== scenarioRequest) return;
    if (!response.ok) {
      renderIssues(data.issues ?? [], errorList);
      status.textContent = data.detail ?? labels.scenarioFailed;
      return;
    }
    if (action === "reset") {
      currentScenario = emptyScenario();
      variants.setApplied(null);
      byId("export-scenario").hidden = true;
      byId("scenario-import").reset();
      renderProcess(data.as_is);
      renderMetrics(data.as_is_metrics);
      status.textContent = labels.scenarioReset;
    } else {
      showScenarioComparison(data);
      status.textContent = labels.scenarioApplied;
    }
    if (live) {
      const technologies = new Map(currentScenario.step_overrides.map(edit => [edit.step_id, edit.technology]));
      for (const group of byId("step-overrides").children) showSavedTechnology(group, technologies.get(group.dataset.stepId));
    } else {
      renderScenarioEditor();
    }
  } catch {
    if (activeProcess.session_id === sessionId && request === scenarioRequest) status.textContent = labels.scenarioFailed;
  } finally {
    if (!live) {
      scenarioEditor.inert = false;
      setProcessControlsDisabled(false);
    }
  }
}

function showScenarioComparison(data) {
  currentScenario = data.scenario;
  variants.setApplied(data);
  byId("export-scenario").hidden = false;
  const result = data.comparison;
  renderProcess(result.as_is, result.to_be);
  renderMetrics(result.as_is_metrics, result.to_be_metrics,
    {...result.delta, waiting_saved_per_case_min: result.waiting_saved_per_case_min}, result.comparison_context, result.to_be);
}

byId("scenario-import").addEventListener("submit", async event => {
  event.preventDefault();
  const file = byId("scenario-file").files[0];
  if (file) await submitScenario(await file.arrayBuffer());
});

scenarioEditor.addEventListener("submit", async event => {
  event.preventDefault();
  await submitScenario(JSON.stringify(editedScenario()));
});
scenarioEditor.addEventListener("input", queueScenario);
scenarioEditor.addEventListener("invalid", event => {
  const section = event.target.closest("details");
  if (section) section.open = true;
}, true);

byId("reset-scenario").addEventListener("click", async () => {
  await submitScenario(undefined, "reset");
});

byId("export-scenario").addEventListener("click", () => {
  const json = JSON.stringify(currentScenario, null, 2) + "\n";
  const url = URL.createObjectURL(new Blob([json], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "scenario.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
});

byId("download-report").addEventListener("click", () => {
  const report = createProcessReport(labels, currentScenario, formatNumber);
  const url = URL.createObjectURL(new Blob(["<!doctype html>\n", report.documentElement.outerHTML], {type: "text/html;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "process-report.html";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
});

byId("print-report").addEventListener("click", () => {
  const report = createProcessReport(labels, currentScenario, formatNumber);
  byId("report-print-frame")?.remove();
  const frame = document.createElement("iframe");
  frame.id = "report-print-frame";
  frame.title = labels.reportTitle;
  frame.tabIndex = -1;
  frame.srcdoc = `<!doctype html>\n${report.documentElement.outerHTML}`;
  frame.addEventListener("load", () => {
    frame.contentWindow.addEventListener("afterprint", () => frame.remove(), {once: true});
    frame.contentWindow.print();
  }, {once: true});
  document.body.append(frame);
});

loadExamples();
