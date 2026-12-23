"""Google ADK tool definition for an explicitly reviewed case analysis."""
from google.adk.agents import Agent
from .agent import analyze
from .schemas import CaseIn

def analyze_guest_message(message: str) -> dict:
    """Classify a guest message and return a policy-gated proposal; never contact guests."""
    return analyze(CaseIn(text=message)).model_dump(mode="json")

root_agent = Agent(name="marginpilot_case_triage", model="gemini-3.5-flash-lite", instruction="Use analyze_guest_message for restaurant guest cases. Never claim a refund, remake, or message was completed. Escalate safety and billing cases to staff.", tools=[analyze_guest_message])
