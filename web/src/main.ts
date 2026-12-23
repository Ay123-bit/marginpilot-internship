type CaseResult = {
  case_id: string; intent: string; status: string; proposed_action: string;
  business_impact: string; draft_response: string;
  estimated_value_usd: number; confidence: number; requires_human: boolean;
  trace: { name: string; detail: string }[];
};

const message = document.querySelector<HTMLTextAreaElement>("#message")!;
const button = document.querySelector<HTMLButtonElement>("#analyze")!;
const result = document.querySelector<HTMLElement>("#result")!;

button.addEventListener("click", async () => {
  if (!message.value.trim()) return;
  button.disabled = true;
  button.textContent = "Analyzing…";
  result.className = "result loading";
  result.textContent = "Reading the guest message and checking review rules…";
  try {
    const response = await fetch("/api/v1/cases/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel: "email", text: message.value })
    });
    if (!response.ok) throw new Error(`Server returned ${response.status}`);
    const data = await response.json() as CaseResult;
    render(data);
  } catch (error) {
    result.className = "result error";
    result.textContent = `Could not analyze the case: ${String(error)}`;
  } finally {
    button.disabled = false;
    button.innerHTML = 'Analyze case <span>→</span>';
  }
});

function render(data: CaseResult): void {
  result.className = "result";
  result.replaceChildren();
  const top = document.createElement("div"); top.className = "result-top";
  const title = document.createElement("h2"); title.textContent = data.intent.replaceAll("_", " ");
  const badge = document.createElement("span"); badge.className = data.requires_human ? "badge review" : "badge proposed";
  badge.textContent = data.requires_human ? "STAFF REVIEW" : "PROPOSED";
  top.append(title, badge);
  const action = document.createElement("p"); action.className = "action"; action.textContent = data.proposed_action;
  const impact = document.createElement("p"); impact.className = "impact"; impact.textContent = `Business impact: ${data.business_impact}`;
  const draftTitle = document.createElement("h3"); draftTitle.textContent = "Unsent owner-tone draft";
  const draft = document.createElement("blockquote"); draft.textContent = data.draft_response;
  const metrics = document.createElement("div"); metrics.className = "metrics";
  metrics.innerHTML = `<div><small>CONFIDENCE</small><strong>${Math.round(data.confidence * 100)}%</strong></div><div><small>VALUE ESTIMATE</small><strong>$${data.estimated_value_usd.toFixed(2)}</strong></div><div><small>CASE STATUS</small><strong>${data.status.replaceAll("_", " ")}</strong></div>`;
  const heading = document.createElement("h3"); heading.textContent = "Decision trace";
  const list = document.createElement("ol"); list.className = "trace";
  for (const item of data.trace) { const li = document.createElement("li"); const name = document.createElement("b"); name.textContent = item.name; const detail = document.createElement("span"); detail.textContent = item.detail; li.append(name, detail); list.append(li); }
  result.append(top, action, impact, draftTitle, draft, metrics, heading, list);
}
