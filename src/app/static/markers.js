export function modelMarker(role, labels) {
  const marker = document.createElement("span");
  marker.className = "model-marker";
  marker.dataset.modelRole = role;
  marker.textContent = labels.modelRoles[role];
  return marker;
}

export function issueMarker(text, tag = "span") {
  const marker = document.createElement(tag);
  marker.className = "issue-marker";
  const label = document.createElement("span");
  label.textContent = text;
  marker.append(label);
  return marker;
}
