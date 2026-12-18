let cases = [];
let selectedIndex = 0;
const reviewStates = new Map();

const el = id => document.getElementById(id);
// Case data is rendered as text, never as markup.
const esc = value => String(value).replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);

function renderList() {
  el("case-list").innerHTML = cases.map((item, index) => `
    <button class="case-button ${index === selectedIndex ? "active" : ""}" data-index="${index}" aria-pressed="${index === selectedIndex}">
      <span>${esc(item.id)}</span>
      <strong>${esc(item.title)}</strong>
      <span class="queue-state">${esc(item.recommendation)}</span>
    </button>
  `).join("");

  document.querySelectorAll(".case-button").forEach(button => {
    button.addEventListener("click", () => {
      selectedIndex = Number(button.dataset.index);
      render();
    });
  });
}

function renderAnalysis(item) {
  el("case-id").textContent = item.id;
  el("case-title").textContent = item.title;
  el("case-summary").textContent = item.summary;
  el("coverage").textContent = item.coverage;
  el("confidence").textContent = item.confidence;
  el("required-action").textContent = item.requiredAction;

  const badge = el("recommendation-badge");
  badge.textContent = item.recommendation;
  badge.className = `recommendation ${item.recommendationClass}`;

  const alert = el("alert");
  if (item.alert) {
    alert.textContent = item.alert.text;
    alert.className = `alert visible ${item.alert.kind}`;
  } else {
    alert.textContent = "";
    alert.className = "alert";
  }

  el("reasoning").innerHTML = item.reasoning.map(reason => `
    <div class="reasoning-item">
      <p>${esc(reason.text)}</p>
      <span class="citation">${reason.cites.map(esc).join(" · ")}</span>
    </div>
  `).join("");

  renderListSection("missing-section", "missing", item.missing);
  renderListSection("contrary-section", "contrary", item.contrary);

  el("evidence-count").textContent = `${item.evidence.length} sources`;
  el("evidence-list").innerHTML = item.evidence.map(source => `
    <article class="evidence-card">
      <div class="evidence-meta"><span>${esc(source.id)}</span><span>${esc(source.section)}</span></div>
      <h4>${esc(source.title)}</h4>
      <p>${esc(source.text)}</p>
    </article>
  `).join("");

  const savedState = reviewStates.get(item.id);
  el("review-state").textContent = savedState || "No action recorded in this local demo.";
  const approve = document.querySelector('[data-action="approve"]');
  approve.disabled = item.recommendationClass !== "covered";
  approve.title = approve.disabled ? "Approval is blocked for mixed or insufficient evidence." : "Record approval in this local demonstration.";
}

function renderListSection(sectionId, listId, items) {
  const section = el(sectionId);
  section.hidden = items.length === 0;
  el(listId).innerHTML = items.map(item => `<li>${esc(item)}</li>`).join("");
}

async function recordAction(action) {
  const item = cases[selectedIndex];
  el("review-state").textContent = "Checking the review boundary…";

  const response = await fetch("/api/reviews", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ caseId: item.id, action })
  });
  const result = await response.json();
  const message = response.ok ? result.message : `Action blocked: ${result.error}`;
  reviewStates.set(item.id, message);
  el("review-state").textContent = message;
}

document.querySelectorAll("[data-action]").forEach(button => {
  button.addEventListener("click", () => {
    recordAction(button.dataset.action).catch(() => {
      el("review-state").textContent = "The local API could not be reached. No action was recorded.";
    });
  });
});

function render() {
  renderList();
  renderAnalysis(cases[selectedIndex]);
}

async function start() {
  const response = await fetch("/api/cases");
  if (!response.ok) {
    throw new Error("Could not load the synthetic case set.");
  }
  cases = await response.json();
  const linked = cases.findIndex(item => item.id === new URLSearchParams(location.search).get("case"));
  if (linked >= 0) selectedIndex = linked;
  el("case-count").textContent = `${cases.length} cases`;
  render();
}

start().catch(error => {
  el("case-list").innerHTML = `<p class="load-error">${error.message} Start the demo with <code>python server.py</code>.</p>`;
});
