import re
import os
import json
from .schemas import CaseIn, CaseOut, Extraction, Intent, TraceStep
from .tracing import tracer

def extract(case: CaseIn) -> Extraction:
    # Prefer a local Ollama model; Gemini remains an optional hosted adapter.
    if os.getenv("OLLAMA_MODEL"):
        import httpx
        base = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        prompt = """Classify this restaurant guest message. Return JSON only with keys intent (one of late_order, missing_item, billing, catering, other), order_id (string or null), mentioned_amount (number or null), urgency (integer 1-5), evidence (array of short exact phrases), confidence (number 0-1). Extract only what the guest said; do not invent facts. Message: """ + case.text
        response = httpx.post(base + "/api/generate", json={"model": os.environ["OLLAMA_MODEL"], "prompt": prompt,
                                  "stream": False, "format": "json", "options": {"temperature": 0}}, timeout=90)
        response.raise_for_status()
        return Extraction.model_validate(json.loads(response.json()["response"]))
    if os.getenv("GEMINI_API_KEY"):
        from google import genai
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        prompt = """Classify this restaurant guest message. Return JSON only, with keys intent (one of late_order, missing_item, billing, catering, other), order_id (string or null), mentioned_amount (number or null), urgency (1-5), evidence (array of short exact phrases), confidence (0-1). Extract only what the guest said; don't invent facts. Message: """ + case.text
        with tracer.start_as_current_span("llm.gemini.extract") as span:
            span.set_attribute("gen_ai.system", "google.gemini")
            span.set_attribute("gen_ai.request.model", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
            response = client.models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), contents=prompt,
                                                       config={"response_mime_type": "application/json",
                                                               "response_schema": Extraction})
        data = json.loads(response.text)
        return Extraction.model_validate(data)
    text = case.text.lower()
    rules = [
        (Intent.missing_item, ("missing", "forgot", "left out", "not in my bag", "did not have", "didn't have")),
        (Intent.late_order, ("late", "waiting", "delay", "promised", "still not ready")),
        (Intent.billing, ("charged", "charge", "bill", "refund", "receipt")),
        (Intent.catering, ("catering", "event", "bulk order", "office lunch")),
    ]
    intent = next((i for i, words in rules if any(w in text for w in words)), Intent.other)
    money = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", case.text)
    order = re.search(r"\b(?:order|#)\s*#?([A-Z0-9-]{4,})\b", case.text, re.I)
    evidence = [w for _, words in rules for w in words if w in text][:5]
    urgent = any(w in text for w in ("allergy", "unsafe", "sick", "wrong person"))
    return Extraction(intent=intent, order_id=order.group(1) if order else None,
                      mentioned_amount=float(money.group(1)) if money else None,
                      urgency=5 if urgent else 4 if intent != Intent.other else 2,
                      evidence=evidence, confidence=.88 if intent != Intent.other else .42)

def analyze(case: CaseIn) -> CaseOut:
    x = extract(case)
    text = case.text.lower()
    safety = any(w in text for w in ("allergy", "unsafe", "sick", "food poisoning", "hurt", "emergency"))
    human = x.confidence < .65 or safety or x.intent in (Intent.billing, Intent.other, Intent.catering)
    actions = {
        Intent.late_order: "Check live order status; offer an approved recovery option after staff confirms delay.",
        Intent.missing_item: "Verify item against ticket; staff may authorize remake or policy credit.",
        Intent.billing: "Match receipt and transaction; route any refund or duplicate-charge decision to staff.",
        Intent.catering: "Collect event date, headcount and budget; prepare a staff-reviewed quote.",
        Intent.other: "Ask one clarifying question and route to the restaurant team.",
    }
    # A guest's total bill is not evidence of recoverable value.
    value = 0
    impacts = {
        Intent.late_order: "Protects repeat-order revenue by resolving a delayed pickup quickly; no savings claimed until order outcome is verified.",
        Intent.missing_item: "Limits avoidable remake/credit cost by checking the ticket before staff chooses recovery.",
        Intent.billing: "Prevents duplicate refund loss by reconciling receipt and transaction before any credit.",
        Intent.catering: "Protects catering revenue by gathering quote details for a staff-reviewed response.",
        Intent.other: "Clarification avoids sending staff down the wrong resolution path and wasting service time.",
    }
    drafts = {
        Intent.late_order: "I’m sorry your pickup is running late. Let me check the order status and find the right next step for you.",
        Intent.missing_item: "I’m sorry an item may be missing. We’ll check your order ticket and help make this right.",
        Intent.billing: "I’m sorry about the billing concern. A team member will check the receipt and charge before we make any adjustment.",
        Intent.catering: "Thanks for reaching out about catering. Our team can help with a quote once we know the date, guest count, and budget.",
        Intent.other: "Thanks for letting us know. Could you share a little more detail so our team can help with the right next step?",
    }
    draft = "I’m sorry this may involve a safety concern. I’m getting a team member to help right away." if safety else drafts[x.intent]
    provider = "Ollama local model" if os.getenv("OLLAMA_MODEL") else "Gemini structured extraction" if os.getenv("GEMINI_API_KEY") else "offline deterministic fallback"
    trace = [TraceStep(name="extract", detail=f"provider={provider}; {x.intent.value}; evidence={x.evidence or ['no strong phrase']}; confidence={x.confidence}"),
             TraceStep(name="policy", detail="Draft uses a warm, concise restaurant-owner voice; no unverified facts or promises. No external action executed."),
             TraceStep(name="economics", detail=f"Business rationale: {impacts[x.intent]} Verified value recorded: ${value:.2f}; guest bill is not treated as recoverable value.")]
    if human: trace.append(TraceStep(name="handoff", detail="Human review required by confidence, intent, or safety rule."))
    return CaseOut(case_id="case-demo-001", intent=x.intent, status="needs_review" if human else "proposed",
                   proposed_action=actions[x.intent], business_impact=impacts[x.intent], draft_response=draft,
                   estimated_value_usd=value, confidence=x.confidence,
                   requires_human=human, trace=trace)
