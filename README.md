# MarginPilot

Restaurant guest case triage with typed LLM extraction, policy rules, durable review queue, and auditable traces. Guest messaging and financial actions are not automatic; Twilio/Gmail helpers are opt-in adapters.

## Stack map

- Python + TypeScript: FastAPI backend and typed browser review console (`web/src/main.ts`).
- Backend/data: FastAPI, Pydantic, SQLAlchemy, Alembic. SQLite is the zero-config local default; PostgreSQL is supported with `DATABASE_URL`. Compose provides PostGIS, used for restaurant location upserts and distance-based nearby searches.
- Analytics: DuckDB reads case aggregates from SQLite locally or PostgreSQL when `DATABASE_URL` points to Postgres (`app/analytics.py`).
- LLMs: Ollama structured JSON is supported locally; Gemini structured output is supported with `GEMINI_API_KEY`; Google ADK agent/tool is in `app/adk_agent.py`.
- Evals/review/tracing: fixture eval runner accepts JSON or JSONL (`python -m app.eval_runner --file path.jsonl`), persistent human review queue, stored per-case policy trace, and OpenTelemetry Gemini spans. Set `OTEL_EXPORTER_OTLP_ENDPOINT` to export LLM spans to your chosen OTLP backend. `evals/cases.json` is synthetic; the JSONL template must be replaced with consented, de-identified real conversations before claiming real-conversation eval coverage.
- Channels: Twilio SMS sender, inbound SMS webhook, and an inbound voice speech-gather flow; Gmail read-only helper. Credentials, public webhook URL, and provider setup are required. Outbound guest messaging is not automatic.
- Delivery: Docker, Docker Compose with PostGIS, Terraform Cloud Run starter, GitHub Actions CI plus tag-triggered Cloud Run deploy (Workload Identity secrets required), pytest.

## Local setup (PowerShell)

```powershell
cd marginpilot
python -m pip install -e ".[dev]"
cd web
npm install
npm run build
cd ..
$env:OLLAMA_MODEL="qwen2.5:3b"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765`. Keep the server terminal open. If port 8765 is busy, select another port. Ollama must be running separately. Gemini can be selected by clearing `OLLAMA_MODEL` and setting `GEMINI_API_KEY`.

## Database and operations

For local PostGIS, run `docker compose up -d db`, then set `DATABASE_URL=postgresql+psycopg://marginpilot:local-dev-only@localhost:5433/marginpilot` and run `alembic upgrade head`. Migrations create case/review storage and a PostGIS restaurant-location table. Add a restaurant with `PUT /api/v1/restaurants/{id}/location` using JSON `{ "name": "Downtown", "latitude": 37.78, "longitude": -122.41 }`; search with `GET /api/v1/restaurants/nearby?latitude=37.78&longitude=-122.41&radius_m=25000`. DuckDB analytics reads SQLite or Postgres cases.

## Twilio voice and SMS

The project loads `.env` automatically. Copy `.env.example` to `.env`, then fill the Twilio Account SID, Auth Token, and a Twilio-owned sender number. Never commit `.env`. For incoming SMS, set the number's Messaging webhook to `https://YOUR_PUBLIC_HOST/api/v1/webhooks/twilio/inbound` (HTTP POST). For calls, set its Voice webhook to `https://YOUR_PUBLIC_HOST/api/v1/webhooks/twilio/voice` (HTTP POST). Set `TWILIO_WEBHOOK_BASE_URL=https://YOUR_PUBLIC_HOST` so signature checks use the public URL when the API sits behind a tunnel or proxy. The voice flow gathers one English speech turn, records the case for human review when policy requires it, speaks a cautious draft, and ends the call; it does not check a POS/order system or claim a refund/remake happened. Trial-account destination, sender, and country restrictions still apply.

Run `python -m app.eval_runner` and `pytest`. To prepare private conversation JSONL locally, use `python -m app.deidentify input.jsonl evals/real_cases.jsonl`, inspect redactions and manually label `intent`/`human`, then run `python -m app.eval_runner --file evals/real_cases.jsonl`. The redactor catches common email/phone/order patterns but cannot guarantee names or unusual identifiers are removed; review every row yourself. Review pending escalations with `GET /api/v1/review-queue`. Docker Compose starts PostGIS, API, and Jaeger; the API exports OTLP spans to Jaeger. Terraform is a Cloud Run service starter; set up Artifact Registry, IAM, secrets, and production database separately before deployment. GitHub Actions runs build, migration, eval, and pytest jobs; its tag deploy requires the documented GCP Workload Identity GitHub secrets and region variable.

## Honest limitations

The eval fixtures are synthetic, not real conversation results; the real-conversation requirement needs consented, de-identified examples and human-reviewed labels from the project owner. Local Jaeger tracing is implemented; Cloud Trace requires a GCP project, APIs/IAM, and an OTLP collector or suitable authenticated export configuration. Twilio/Gmail and cloud deployments need credentials and have not been verified against the user's live accounts. ADK/Gemini need credentials and network access. No real customer, POS, or financial action should be claimed from this demo. The project does not include company-owned data or credentials.
