# Real conversation evals

`real_cases.jsonl` starts with one user-shared Twilio test SMS. The phone number and other account details were not copied. Its manually checked labels are `intent=late_order` and `human=false`, matching the current policy for an ordinary late pickup message.

Add only conversations you have permission to use. Remove names, phone numbers, email addresses, addresses, order/customer IDs, and any other identifying details. Then manually check the `intent` and `human` labels against the policy in `app/agent.py`. Keep one JSON object per line with at least `id`, `text`, `intent`, and `human`. The redaction helper is only a first pass; inspect every output row.

Run with the deterministic fallback (no model credentials needed):

```powershell
$env:OLLAMA_MODEL = ""
$env:GEMINI_API_KEY = ""
python -m app.eval_runner --file evals/real_cases.jsonl
```

To evaluate a configured LLM instead, set the desired provider environment variables and run the same command. This is a tiny starter set, not enough data to claim broad real-world accuracy.
