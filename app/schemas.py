from enum import StrEnum
from pydantic import BaseModel, Field

class Channel(StrEnum):
    email = "email"
    voice = "voice"
    sms = "sms"

class Intent(StrEnum):
    late_order = "late_order"
    missing_item = "missing_item"
    billing = "billing"
    catering = "catering"
    other = "other"

class CaseIn(BaseModel):
    restaurant_id: str = "demo-bistro"
    channel: Channel = Channel.email
    text: str = Field(min_length=3, max_length=5000)

class RestaurantLocationIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class Extraction(BaseModel):
    intent: Intent
    order_id: str | None = None
    mentioned_amount: float | None = None
    urgency: int = Field(ge=1, le=5)
    evidence: list[str]
    confidence: float = Field(ge=0, le=1)

class TraceStep(BaseModel):
    name: str
    detail: str

class CaseOut(BaseModel):
    case_id: str
    intent: Intent
    status: str
    proposed_action: str
    business_impact: str
    draft_response: str
    estimated_value_usd: float
    confidence: float
    requires_human: bool
    trace: list[TraceStep]
