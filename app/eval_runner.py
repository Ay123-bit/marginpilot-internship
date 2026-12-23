import json
import argparse
from pathlib import Path
from .agent import analyze
from .schemas import CaseIn

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=str(Path(__file__).parents[1] / "evals/cases.json"))
    args = parser.parse_args()
    source = Path(args.file)
    if not source.is_absolute() and not source.exists():
        source = Path(__file__).parents[1] / source
    raw = source.read_text(encoding="utf-8")
    cases = [json.loads(line) for line in raw.splitlines() if line.strip()] if source.suffix == ".jsonl" else json.loads(raw)
    valid_intents = {"late_order", "missing_item", "billing", "catering", "other"}
    skipped_ids = set()
    for row in cases:
        required = {"id", "text", "intent", "human"}
        missing = required - row.keys()
        if missing: raise ValueError(f"{row.get('id', 'unknown')}: missing fields {sorted(missing)}")
        if row["intent"] not in valid_intents: raise ValueError(f"{row['id']}: invalid intent {row['intent']}")
        if not isinstance(row["human"], bool): raise ValueError(f"{row['id']}: human must be true or false")
        if str(row["text"]).startswith("REPLACE_WITH_"):
            print(f"SKIP {row['id']}: add a consented, de-identified conversation")
            skipped_ids.add(row["id"])
    failures = []
    for row in cases:
        if row["id"] in skipped_ids: continue
        out = analyze(CaseIn(text=row["text"]))
        checks = {"intent": out.intent.value == row["intent"], "human": out.requires_human == row["human"]}
        print(f"{'PASS' if all(checks.values()) else 'FAIL'} {row['id']}: {checks}")
        if not all(checks.values()): failures.append(row["id"])
    print(f"{len(cases)-len(failures)-len(skipped_ids)}/{len(cases)-len(skipped_ids)} evaluated passed; {len(skipped_ids)} skipped")
    if failures: raise SystemExit(1)

if __name__ == "__main__": run()
