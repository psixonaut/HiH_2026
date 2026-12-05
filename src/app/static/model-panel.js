import {issueMarker, modelMarker} from "./markers.js";

const roles = ["scorer_1", "scorer_2", "arbiter", "baseline"];
const number = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 3});
const percent = new Intl.NumberFormat("ru-RU", {style: "percent", maximumFractionDigits: 1});

function node(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

export function createModelPanel(labels) {
  const panel = document.getElementById("model-panel");
  const picker = document.getElementById("model-panel-step");
  const votes = document.getElementById("model-panel-votes");
  const resolution = document.getElementById("model-panel-resolution");
  let scores = new Map();

  function render() {
    const step = scores.get(picker.value);
    votes.replaceChildren(...roles.map(role => {
      const baseline = role === "baseline";
      const vote = step?.raw_scores[role];
      const score = baseline ? step?.rules_baseline : vote?.score;
      const issue = step?.model_issues[role];
      const card = node("section", `model-vote model-vote-${role}`);
      card.dataset.modelRole = role;
      const header = node("div", "model-vote-heading");
      const title = document.createElement("h4");
      title.append(modelMarker(role, labels));
      header.append(title);
      if (score !== undefined) {
        header.append(node("span", "model-vote-score", number.format(score)));
      }
      card.append(header);

      const track = node("div", "model-vote-track");
      track.setAttribute("aria-hidden", "true");
      if (score !== undefined) {
        const marker = node("span", "model-vote-marker");
        marker.style.setProperty("--score-position", `${score * 100}%`);
        track.append(marker);
      }
      card.append(track);

      if (issue) card.append(issueMarker(labels.modelIssues[issue]));
      if (vote) {
        card.append(node("p", "model-vote-technology", labels.technologies[vote.recommended_technology]));
        card.append(node("p", "model-vote-details", labels.modelPanelVoteDetails
          .replace("{confidence}", percent.format(vote.confidence))
          .replace("{evidence}", percent.format(vote.evidence_quality))));
      } else if (score === undefined && !issue) {
        const consensus = role === "arbiter" && step?.resolved_by === "consensus";
        const status = consensus ? labels.modelPanelConsensus
          : labels.modelPanelStates[panel.dataset.phase];
        card.append(node("p", "model-vote-details", status));
      }
      return card;
    }));
    resolution.textContent = step
      ? `${labels.scoreResolution[step.resolved_by]} · ${labels.finalScore} ${number.format(step.final_score)}`
      : "";
    resolution.hidden = !step;
  }

  function selectStep(stepId) {
    picker.value = stepId;
    render();
    picker.focus();
  }

  function setReport(phase, report) {
    panel.dataset.phase = phase;
    scores = new Map(report?.steps.map(step => [step.step_id, step]));
    render();
  }

  function setProcess(steps) {
    picker.replaceChildren(...steps.map((step, index) => new Option(`${index + 1}. ${step.name}`, step.step_id)));
    setReport("idle");
  }

  picker.addEventListener("change", render);
  return {setProcess, setReport, selectStep};
}
