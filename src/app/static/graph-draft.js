const policyOrder = ["allow", "human_review", "manual_only"];

export function createGraphDraft(labels, fetchRequest, renderIssues) {
  const byId = id => document.getElementById(id);
  const panel = byId("graph-draft");
  const form = byId("graph-draft-form");
  const source = byId("draft-json");
  const picker = byId("draft-step");
  const next = byId("draft-next");
  const download = byId("draft-download");
  const status = byId("draft-status");
  const issues = byId("draft-issues");
  let version = 0;

  function readGraph() {
    try {
      const process = JSON.parse(source.value);
      if (!Array.isArray(process?.steps)) return null;
      const ids = new Set();
      for (const step of process.steps) {
        if (typeof step?.step_id !== "string" || !step.step_id || ids.has(step.step_id)
            || !Array.isArray(step.next_steps) || !step.next_steps.every(id => typeof id === "string")) return null;
        ids.add(step.step_id);
      }
      return process;
    } catch {
      return null;
    }
  }

  function stepLabel(step) {
    return typeof step.name === "string" && step.name ? `${step.name} · ${step.step_id}` : step.step_id;
  }

  function renderLinks(process) {
    const steps = process?.steps ?? [];
    const current = steps.find(step => step.step_id === picker.value);
    next.replaceChildren(new Option(labels.graphDraftEnd, ""),
      ...steps.filter(step => step !== current).map(step => new Option(stepLabel(step), step.step_id)));
    next.value = current?.next_steps[0] ?? "";
    const list = byId("draft-links");
    list.replaceChildren(...steps.map(step => {
      const item = document.createElement("li");
      item.textContent = `${stepLabel(step)} → ${step.next_steps.join(", ") || labels.graphDraftEnd}`;
      return item;
    }));
    for (const button of form.querySelectorAll("[data-draft-action]")) {
      const action = button.dataset.draftAction;
      button.disabled = !process || (action === "merge" ? !steps[picker.selectedIndex + 1] : action !== "add" && !current);
    }
  }

  function refresh(selectedId = picker.value) {
    const process = readGraph();
    picker.replaceChildren(...(process?.steps ?? []).map(step => new Option(stepLabel(step), step.step_id)));
    if (process?.steps.some(step => step.step_id === selectedId)) picker.value = selectedId;
    renderLinks(process);
  }

  function markDraft(note = labels.graphDraftChanged) {
    version += 1;
    download.disabled = true;
    renderIssues([], issues);
    status.textContent = note;
  }

  function editGraph(action) {
    const process = readGraph();
    if (!process) {
      markDraft(labels.graphDraftShape);
      return;
    }
    const steps = process.steps;
    const index = steps.findIndex(step => step.step_id === picker.value);
    const step = steps[index];
    let selected = step?.step_id;
    let note;
    if (action === "add") {
      const newId = byId("draft-new-id").value.trim();
      if (!newId || steps.some(candidate => candidate.step_id === newId)) {
        markDraft(labels.graphDraftAddFailed);
        byId("draft-new-id").focus();
        return;
      }
      const added = {step_id: newId, name: "", role: "", action_type: "other", processing_min: null, waiting_min: null,
        automation_policy: "manual_only", next_steps: step ? step.next_steps : []};
      if (step) step.next_steps = [newId];
      steps.splice(index + 1, 0, added);
      byId("draft-new-id").value = "";
      selected = newId;
      note = labels.graphDraftAdded;
    } else if (action === "link" && step) {
      step.next_steps = next.value ? [next.value] : [];
    } else if (action === "remove" && step) {
      steps.splice(index, 1);
      for (const candidate of steps) {
        candidate.next_steps = candidate.next_steps.flatMap(id => id === step.step_id ? step.next_steps : [id]);
      }
      selected = steps[Math.max(0, index - 1)]?.step_id;
    } else if (action === "merge" && step && steps[index + 1]) {
      const following = steps[index + 1];
      step.name = [step, following].map(stepLabel).join(" / ");
      step.role = step.role === following.role ? step.role : "";
      step.action_type = step.action_type === following.action_type ? step.action_type : "other";
      const strongest = Math.max(policyOrder.indexOf(step.automation_policy), policyOrder.indexOf(following.automation_policy));
      step.automation_policy = policyOrder[strongest] ?? "manual_only";
      for (const time of ["processing_min", "waiting_min"]) {
        step[time] = Number.isFinite(step[time]) && Number.isFinite(following[time]) ? step[time] + following[time] : null;
      }
      delete step.error_rate;
      const description = [step.description, following.description].filter(value => typeof value === "string" && value);
      if (description.length) step.description = description.join("\n");
      steps.splice(index + 1, 1);
      step.next_steps = following.next_steps;
      for (const candidate of steps) {
        if (candidate !== step) candidate.next_steps = candidate.next_steps.map(id => id === following.step_id ? step.step_id : id);
      }
      note = labels.graphDraftMerged;
    }
    source.value = `${JSON.stringify(process, null, 2)}\n`;
    markDraft(note);
    refresh(selected);
  }

  picker.addEventListener("change", () => renderLinks(readGraph()));
  source.addEventListener("input", () => markDraft());
  source.addEventListener("change", () => refresh());
  for (const button of form.querySelectorAll("[data-draft-action]")) {
    button.addEventListener("click", () => editGraph(button.dataset.draftAction));
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const request = ++version;
    download.disabled = true;
    try {
      const response = await fetchRequest("/api/processes/graph-draft/validate", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: source.value,
      });
      const data = await response.json();
      if (request !== version) return;
      renderIssues(data.issues ?? [], issues);
      status.textContent = response.ok ? labels.graphDraftReady : labels.graphDraftFailed;
      download.disabled = !response.ok;
    } catch {
      if (request === version) status.textContent = labels.graphDraftFailed;
    }
  });

  download.addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([source.value], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "draft-process.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  });

  return {
    setSource(process) {
      source.value = `${JSON.stringify(process, null, 2)}\n`;
      panel.hidden = false;
      panel.open = false;
      byId("draft-new-id").value = "";
      markDraft("");
      refresh("");
    },
  };
}
