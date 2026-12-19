"use strict";

const incident = document.getElementById("incident");

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(typeof detail.detail === "string" ? detail.detail : `Request failed (${response.status})`);
  }
}

if (incident) {
  incident.addEventListener("click", async (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    const { approve, reject, rollback } = button.dataset;
    const error = document.getElementById("action-error");
    error.textContent = "";
    button.disabled = true;
    try {
      if (approve) {
        const box = button.closest(".action").querySelector("textarea");
        let params;
        try {
          params = JSON.parse(box.value);
        } catch {
          throw new Error("The parameters are not valid JSON.");
        }
        const changed = JSON.stringify(params) !== JSON.stringify(JSON.parse(box.dataset.original));
        await post(`/v1/actions/${approve}/approve`, changed ? { params } : {});
      } else if (reject) {
        await post(`/v1/actions/${reject}/reject`);
      } else if (rollback) {
        await post(`/v1/actions/${rollback}/rollback`);
      }
      location.reload();
    } catch (problem) {
      error.textContent = problem.message;
      button.disabled = false;
    }
  });

  if (incident.dataset.live === "yes") {
    const source = new EventSource(`/v1/incidents/${incident.dataset.id}/stream`);
    let first = true;
    source.addEventListener("update", () => {
      // The first message describes the page as rendered. Never reload over an edit in progress.
      const editing = document.activeElement?.tagName === "TEXTAREA";
      if (!first && !editing) location.reload();
      first = false;
    });
    source.addEventListener("end", () => source.close());
  }
}
