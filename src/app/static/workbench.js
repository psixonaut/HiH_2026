const labels = await fetch("/i18n/ru.json").then(response => response.json());
document.title = labels.appName;
for (const element of document.querySelectorAll("[data-label]")) {
  element.textContent = labels[element.dataset.label];
}

const byId = id => document.getElementById(id);
const form = byId("process-form");
const graph = byId("process-graph");
const issues = byId("issues");

function renderIssues(details) {
  issues.replaceChildren(...details.map(issue => {
    const item = document.createElement("li");
    const path = issue.path.length ? `${issue.path.join(" / ")} — ` : "";
    item.textContent = path + issue.message;
    return item;
  }));
  issues.hidden = !details.length;
}

function renderProcess(process) {
  const name = byId("process-name");
  name.textContent = process.name;
  name.hidden = false;
  byId("empty-graph").hidden = true;
  graph.replaceChildren(...process.steps.map(step => {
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
    node.append(heading, role);
    return node;
  }));
  graph.hidden = false;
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
    status.textContent = labels.uploaded;
  } catch {
    status.textContent = labels.uploadFailed;
  } finally {
    upload.disabled = false;
  }
});
