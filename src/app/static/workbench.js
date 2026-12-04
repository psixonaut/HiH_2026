const labels = await fetch("/i18n/ru.json").then(response => response.json());
document.title = labels.appName;
for (const element of document.querySelectorAll("[data-label]")) {
  element.textContent = labels[element.dataset.label];
}

const byId = id => document.getElementById(id);
const form = byId("process-form");
const graph = byId("process-graph");
const issues = byId("issues");
const scenarioEditor = byId("scenario-editor");
let activeProcess;
let currentScenario;
const number = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 2});
const percent = new Intl.NumberFormat("ru-RU", {style: "percent", maximumFractionDigits: 2});
const formatNumber = value => value == null ? labels.unavailable : number.format(value);

function renderIssues(details, target = issues) {
  target.replaceChildren(...details.map(issue => {
    const item = document.createElement("li");
    const path = issue.path.length ? `${issue.path.join(" / ")} — ` : "";
    item.textContent = path + issue.message;
    return item;
  }));
  target.hidden = !details.length;
}

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function renderProcess(process, toBe) {
  const name = byId("process-name");
  name.textContent = process.name;
  name.hidden = false;
  byId("empty-graph").hidden = true;
  graph.replaceChildren(...process.steps.map((step, index) => {
    const node = document.createElement("li");
    node.className = "process-step";
    node.dataset.stepId = step.step_id;
    if (step.next_steps.length) {
      node.dataset.nextStep = step.next_steps[0];
    }

    const heading = document.createElement("h3");
    heading.textContent = step.name;
    const role = document.createElement("p");
    role.textContent = step.role;
    const errorRate = step.error_rate == null ? labels.unavailable : percent.format(step.error_rate);
    const signals = element("p", `${labels.policies[step.automation_policy]} · ${labels.errorRate} ${errorRate}`);
    const times = document.createElement("div");
    times.className = "step-times";
    times.append(stepTimes(labels.asIs, step));
    if (toBe) times.append(stepTimes(labels.toBe, toBe.steps[index]));
    node.append(heading, role, signals, times);
    return node;
  }));
  graph.hidden = false;
}

function stepTimes(title, step) {
  const block = document.createElement("div");
  block.className = "time-block";
  block.append(
    element("strong", title),
    element("span", `${labels.processing} ${formatNumber(step.processing_min)} ${labels.minutes}`),
    element("span", `${labels.waiting} ${formatNumber(step.waiting_min)} ${labels.minutes}`),
  );
  return block;
}

function renderMetrics(before, after, delta) {
  const table = byId("kpi-table");
  table.replaceChildren();
  const header = table.createTHead().insertRow();
  for (const column of [labels.metric, labels.asIs, ...(after ? [labels.toBe] : [])]) {
    const cell = element("th", column);
    cell.scope = "col";
    header.append(cell);
  }
  const body = table.createTBody();
  for (const [key, title] of Object.entries(labels.metrics)) {
    const row = body.insertRow();
    const heading = element("th", title);
    heading.scope = "row";
    row.append(heading, element("td", formatNumber(before[key])));
    if (after) row.append(element("td", formatNumber(after[key])));
  }
  byId("savings").replaceChildren(...(delta ? Object.entries(labels.savings).map(([key, title]) => {
    const pair = document.createElement("div");
    pair.append(element("dt", title), element("dd", formatNumber(delta[key])));
    return pair;
  }) : []));
  byId("savings").hidden = !delta;
  byId("kpi-panel").hidden = false;
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const file = byId("process-file").files[0];
  if (!file) return;

  const upload = form.querySelector("button");
  const status = byId("upload-status");
  renderIssues([]);
  upload.disabled = true;
  status.textContent = labels.uploading;
  try {
    const response = await fetch("/api/processes", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: await file.arrayBuffer(),
    });
    const data = await response.json();
    if (!response.ok) {
      renderIssues(data.issues ?? []);
      status.textContent = labels.uploadFailed;
      return;
    }
    renderProcess(data.as_is);
    renderMetrics(data.as_is_metrics);
    activeProcess = data;
    currentScenario = {
      scenario_id: "user-scenario",
      process_id: data.as_is.process_id,
      name: labels.scenarioName,
      step_overrides: [],
    };
    byId("scenario-import").reset();
    byId("scenario-status").textContent = "";
    renderIssues([], byId("scenario-issues"));
    renderScenarioEditor();
    byId("scenario-panel").hidden = false;
    status.textContent = labels.uploaded;
  } catch {
    status.textContent = labels.uploadFailed;
  } finally {
    upload.disabled = false;
  }
});

function field(name, control) {
  control.name = name;
  const label = document.createElement("label");
  label.append(labels[name], control);
  return label;
}

function renderScenarioEditor() {
  const overrides = new Map(currentScenario.step_overrides.map(item => [item.step_id, item]));
  byId("step-overrides").replaceChildren(...activeProcess.as_is.steps.map(step => {
    const item = overrides.get(step.step_id) ?? {};
    const group = document.createElement("details");
    group.dataset.stepId = step.step_id;
    const heading = document.createElement("summary");
    heading.textContent = step.name;
    if (item.technology) {
      const selected = document.createElement("span");
      selected.className = "selected-technology";
      selected.textContent = labels.technologies[item.technology];
      heading.append(selected);
    }
    const controls = document.createElement("div");
    controls.className = "override-controls";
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
    group.append(heading, controls);
    return group;
  }));
}

function editedScenario() {
  const previous = new Map(currentScenario.step_overrides.map(item => [item.step_id, item]));
  const edits = [];
  for (const group of byId("step-overrides").children) {
    const step_id = group.dataset.stepId;
    const technology = group.querySelector("[name=technology]").value;
    if (!technology) continue;
    const edit = {...previous.get(step_id), step_id, technology};
    for (const name of ["rationale", "human_control"]) {
      const control = group.querySelector(`[name=${name}]`);
      if (control?.value) edit[name] = control.value;
      else delete edit[name];
    }
    edits.push(edit);
  }
  return {...currentScenario, step_overrides: edits};
}

async function submitScenario(body) {
  const sessionId = activeProcess.session_id;
  const status = byId("scenario-status");
  const errorList = byId("scenario-issues");
  renderIssues([], errorList);
  status.textContent = labels.uploading;
  const buttons = byId("scenario-panel").querySelectorAll("button");
  for (const button of buttons) button.disabled = true;
  try {
    const response = await fetch(`/api/processes/${sessionId}/scenario`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body,
    });
    const data = await response.json();
    if (activeProcess.session_id !== sessionId) return;
    if (!response.ok) {
      renderIssues(data.issues ?? [], errorList);
      status.textContent = data.detail ?? labels.scenarioFailed;
      return;
    }
    currentScenario = data.scenario;
    const result = data.comparison;
    renderProcess(result.as_is, result.to_be);
    renderMetrics(result.as_is_metrics, result.to_be_metrics, result.delta);
    renderScenarioEditor();
    status.textContent = labels.scenarioApplied;
  } catch {
    if (activeProcess.session_id === sessionId) status.textContent = labels.scenarioFailed;
  } finally {
    for (const button of buttons) button.disabled = false;
  }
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
