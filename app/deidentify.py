"""Prepare a local JSONL conversation file for human review before eval."""
import argparse
import json
import re
from pathlib import Path

PATTERNS = [
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), "[EMAIL]"),
    (re.compile(r"(?<!\w)(?:\+?1[ .-]?)?(?:\(?\d{3}\)?[ .-]?)\d{3}[ .-]?\d{4}(?!\w)"), "[PHONE]"),
    (re.compile(r"\b(?:order\s*(?:id|number|#)?\s*[:#-]?\s*)[A-Z0-9-]{4,}\b", re.I), "[ORDER]"),
]
SENSITIVE_KEYS = {"name", "customer_name", "email", "phone", "address", "order_id", "customer_id"}

def redact(text: str) -> str:
    for pattern, replacement in PATTERNS: text = pattern.sub(replacement, text)
    return text

def prepare(source: Path, target: Path) -> int:
    project_root = Path(__file__).parents[1]
    if not source.is_absolute() and not source.exists(): source = project_root / source
    if not target.is_absolute() and not target.parent.exists(): target = project_root / target
    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}. Create it first with one JSON object per line (id and text).")
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with source.open(encoding="utf-8") as inp, target.open("w", encoding="utf-8") as out:
        for line in inp:
            if not line.strip(): continue
            row = json.loads(line)
            for key in list(row):
                if key.lower() in SENSITIVE_KEYS: row.pop(key)
            row["text"] = redact(str(row.get("text", "")))
            # Labels are deliberately left for a human reviewer to supply.
            row.setdefault("intent", "other")
            row.setdefault("human", True)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redact common identifiers from a local conversation JSONL")
    parser.add_argument("source", help="Input JSONL with id and text fields")
    parser.add_argument("target", help="Output JSONL; inspect and correct labels before eval")
    args = parser.parse_args()
    print(f"Prepared {prepare(Path(args.source), Path(args.target))} rows; manually inspect redaction and labels before running evals.")
