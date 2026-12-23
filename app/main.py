from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pathlib import Path
from .agent import analyze
from .schemas import CaseIn, RestaurantLocationIn
from .db import SessionLocal, engine
from .models import CaseRecord
from .analytics import summarize_cases
from uuid import uuid4
import os
from sqlalchemy import text
from xml.sax.saxutils import escape

app = FastAPI(title="MarginPilot", version="0.1.0", description="Auditable restaurant revenue recovery agent")

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/api/v1/cases/analyze")
def analyze_case(case: CaseIn):
    result = analyze(case)
    result.case_id = str(uuid4())
    with SessionLocal() as session:
        session.add(CaseRecord(id=result.case_id, restaurant_id=case.restaurant_id, channel=case.channel.value,
            message=case.text, intent=result.intent.value, status=result.status, confidence=result.confidence,
            requires_human=result.requires_human, trace=[step.model_dump() for step in result.trace]))
        session.commit()
    return result

@app.get("/api/v1/review-queue")
def review_queue():
    with SessionLocal() as session:
        return [{"case_id": row.id, "intent": row.intent, "channel": row.channel, "message": row.message,
                 "confidence": row.confidence, "trace": row.trace, "created_at": row.created_at}
                for row in session.query(CaseRecord).filter_by(requires_human=True).order_by(CaseRecord.created_at.desc()).limit(100).all()]

@app.post("/api/v1/review-queue/{case_id}/decision")
def review_decision(case_id: str, decision: str, reviewer: str):
    if decision not in {"resolved", "needs_followup"} or not reviewer.strip():
        raise HTTPException(422, "Use resolved or needs_followup and provide reviewer name")
    with SessionLocal() as session:
        row = session.get(CaseRecord, case_id)
        if row is None: raise HTTPException(404, "Case not found")
        row.status = decision
        row.requires_human = False
        row.reviewed_by = reviewer
        session.commit()
        return {"case_id": row.id, "status": row.status, "reviewed_by": row.reviewed_by}

@app.post("/api/v1/webhooks/twilio/inbound")
async def twilio_inbound(request: Request):
    form = await request.form()
    _validate_twilio_webhook(request, form)
    message = str(form.get("Body", "")).strip()
    if not message: raise HTTPException(422, "Empty message")
    case = CaseIn(channel="sms", text=message)
    result = analyze_case(case)
    # Empty TwiML acknowledges the webhook without sending an automated guest reply.
    return Response(content="<Response></Response>", media_type="application/xml", headers={"X-MarginPilot-Case": result.case_id})

def _validate_twilio_webhook(request: Request, form) -> None:
    """Validate Twilio signatures; set TWILIO_WEBHOOK_BASE_URL behind a proxy if needed."""
    from twilio.request_validator import RequestValidator
    token = os.getenv("TWILIO_AUTH_TOKEN")
    signature = request.headers.get("X-Twilio-Signature", "")
    url = _twilio_public_url(request, request.url.path)
    if not token or not RequestValidator(token).validate(url, dict(form), signature):
        raise HTTPException(403, "Invalid Twilio signature")

def _twilio_public_url(request: Request, path: str) -> str:
    base_url = os.getenv("TWILIO_WEBHOOK_BASE_URL", "").rstrip("/")
    return f"{base_url}{path}" if base_url else str(request.base_url).rstrip("/") + path

@app.post("/api/v1/webhooks/twilio/voice")
async def twilio_voice_inbound(request: Request):
    """Start a short Twilio speech-gather interaction for an inbound call."""
    form = await request.form()
    _validate_twilio_webhook(request, form)
    from twilio.twiml.voice_response import VoiceResponse, Gather
    response = VoiceResponse()
    gather = Gather(input="speech", action=_twilio_public_url(request, "/api/v1/webhooks/twilio/voice/turn"), method="POST",
                    language="en-US", speech_timeout="auto", timeout=5)
    gather.say("Thank you for calling. Briefly tell us what happened with your order.", language="en-US")
    response.append(gather)
    response.say("I did not catch that. Please call again or contact the restaurant team.", language="en-US")
    response.hangup()
    return Response(content=str(response), media_type="application/xml")

@app.post("/api/v1/webhooks/twilio/voice/turn")
async def twilio_voice_turn(request: Request):
    """Analyze caller speech and speak a draft; a human still handles case resolution."""
    form = await request.form()
    _validate_twilio_webhook(request, form)
    transcript = str(form.get("SpeechResult", "")).strip()
    if len(transcript) < 3:
        response_xml = "<Response><Say>I could not understand that. Please call the restaurant team for help.</Say><Hangup/></Response>"
        return Response(content=response_xml, media_type="application/xml")
    case = CaseIn(channel="voice", text=transcript)
    result = analyze_case(case)
    response_xml = (
        "<Response><Say>" + escape(result.draft_response) +
        " A team member will review your request. Thank you for calling.</Say><Hangup/></Response>"
    )
    return Response(content=response_xml, media_type="application/xml", headers={"X-MarginPilot-Case": result.case_id})

@app.get("/api/v1/integrations/gmail/unread")
def gmail_unread(max_results: int = 20):
    from .integrations import gmail_service
    try:
        service = gmail_service()
        messages = service.users().messages().list(userId="me", q="is:unread", maxResults=min(max_results, 50)).execute().get("messages", [])
        result = []
        for item in messages:
            msg = service.users().messages().get(userId="me", id=item["id"], format="full").execute()
            headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
            result.append({"id": item["id"], "from": headers.get("from", ""), "subject": headers.get("subject", ""), "snippet": msg.get("snippet", "")})
        return result
    except Exception as exc:
        raise HTTPException(503, f"Gmail integration unavailable: {type(exc).__name__}")

@app.get("/api/v1/analytics/cases")
def case_analytics():
    return summarize_cases()

@app.put("/api/v1/restaurants/{restaurant_id}/location")
def set_restaurant_location(restaurant_id: str, location: RestaurantLocationIn):
    if engine.dialect.name != "postgresql":
        raise HTTPException(503, "Restaurant geospatial search requires the PostGIS database profile")
    with SessionLocal() as session:
        session.execute(text("""INSERT INTO restaurant_locations (restaurant_id, name, location)
            VALUES (:id, :name, ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography)
            ON CONFLICT (restaurant_id) DO UPDATE SET name = EXCLUDED.name, location = EXCLUDED.location"""),
            {"id": restaurant_id, "name": location.name, "latitude": location.latitude, "longitude": location.longitude})
        session.commit()
    return {"restaurant_id": restaurant_id, "name": location.name, "saved": True}

@app.get("/api/v1/restaurants/nearby")
def nearby_restaurants(latitude: float, longitude: float, radius_m: float = 25000):
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180 or not 0 < radius_m <= 500000:
        raise HTTPException(422, "Coordinates or radius are out of range")
    if engine.dialect.name != "postgresql":
        raise HTTPException(503, "Restaurant geospatial search requires the PostGIS database profile")
    query = text("""SELECT restaurant_id, name,
        ST_Distance(location, ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography) AS distance_m
        FROM restaurant_locations
        WHERE ST_DWithin(location, ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography, :radius_m)
        ORDER BY distance_m LIMIT 100""")
    with SessionLocal() as session:
        rows = session.execute(query, {"latitude": latitude, "longitude": longitude, "radius_m": radius_m}).mappings().all()
        return [dict(row) for row in rows]

@app.get("/")
def console():
    return FileResponse(Path(__file__).parents[1] / "web" / "dist" / "index.html")

@app.get("/assets/{filename}")
def frontend_asset(filename: str):
    return FileResponse(Path(__file__).parents[1] / "web" / "dist" / "assets" / filename)
