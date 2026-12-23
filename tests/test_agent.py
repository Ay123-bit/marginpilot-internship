from app.agent import analyze
from app.schemas import CaseIn

def test_billing_is_handed_to_staff():
    result = analyze(CaseIn(text="I was charged twice, please refund me"))
    assert result.requires_human
    assert "staff" in result.proposed_action

def test_payment_amount_is_not_refund_promise():
    result = analyze(CaseIn(text="My meal was late. I paid $42."))
    assert result.estimated_value_usd == 0
    assert "not treated as recoverable value" in result.trace[-1].detail

def test_allergy_escalates():
    result = analyze(CaseIn(text="I have a peanut allergy, this is unsafe"))
    assert result.requires_human
    assert "team member" in result.draft_response

def test_every_case_has_business_rationale_and_unsent_reply():
    result = analyze(CaseIn(text="My fries were missing"))
    assert result.business_impact
    assert result.draft_response
    assert "ticket" in result.business_impact
