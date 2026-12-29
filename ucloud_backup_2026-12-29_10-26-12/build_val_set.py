import json
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
RESULTS_DIR = APP_DIR / "results"
OUT_FILE = APP_DIR / "validation_data.jsonl"


def main() -> None:
    rows = []
    for path in sorted(RESULTS_DIR.glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        for f in report.get("findings", []):
            ex = f.get("extraction", {})
            cl = f.get("classification", {})
            passages = f.get("passages", [])
            text = "\n\n".join(p.get("text", "") for p in passages if p.get("text"))
            if not text:
                continue

            labels = {
                "found": str(ex.get("found", False)),
                "value": str(ex.get("numeric_value") if ex.get("numeric_value") is not None else "None"),
                "ambiguous": str(ex.get("ambiguous", False)),
                "conflicting": str(ex.get("conflicting", False)),
                "category": str(cl.get("category", "")),
                "subcategory": str(cl.get("subcategory", "")),
                "status": str(f.get("status", "flag")),
                "requires_review": str(f.get("status") == "flag"),
            }
            rows.append({
                "parameter_key": f.get("key"),
                "data": text,
                "labels": labels,
            })

    OUT_FILE.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + ("\n" if rows else ""),
        encoding="utf-8",
    )
    print(f"Skrev {len(rows)} rækker til {OUT_FILE}")


if __name__ == "__main__":
    main()