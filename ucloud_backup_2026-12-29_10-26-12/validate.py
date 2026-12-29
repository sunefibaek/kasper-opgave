"""validate.py - runs the app's core on the generated pages."""
import asyncio, csv, json
from pathlib import Path
import matplotlib.pyplot as plt
from sklearn.metrics import accuracy_score, classification_report, precision_recall_fscore_support
import core_functionality as core

HERE = Path(__file__).parent
DATA = HERE / "generated-data.jsonl"

async def run_case(c, limit):
    async with limit:
        p = core.PARAMETERS[c["key"]]
        passages = core._chunk_pages([{"page": 1, "text": c["text"]}])
        ex = await core._extract(p["label"], p["description"], passages)
        cl = await core._classify(p["label"], ex)
        flags = core.validate_finding(c["key"], ex, cl, passages)
        correct = ex.numeric_value is not None and abs(ex.numeric_value - c["value"]) < 0.01
        return {"id": c["id"], "case": c["case"], "truth": c["value"], "predicted": ex.numeric_value,
                "found": ex.found, "correct": correct,
                "category": c["category"], "pred_category": cl.subcategory,
                "flagged": bool(flags), "flags": " | ".join(flags)}

def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    return p, r, 2 * p * r / (p + r) if p + r else 0

async def main():
    cases = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines()]
    limit = asyncio.Semaphore(4)
    rows = await asyncio.gather(*(run_case(c, limit) for c in cases))

    present = [r for r in rows if r["case"] == "present"]
    absent = [r for r in rows if r["case"] == "absent"]
    tp = sum(r["found"] and r["correct"] for r in present)
    wrong = sum(r["found"] and not r["correct"] for r in present)
    missed = sum(not r["found"] for r in present)
    invented = sum(r["found"] for r in absent)
    tn = len(absent) - invented

    scores = {}
    scores["Extraction"] = prf(tp, wrong + invented, missed + wrong)
    acc_ex = (tp + tn) / (len(present) + len(absent))
    flag_true = [r["case"] != "present" or not r["correct"] for r in rows]  # wrong values must also be flagged
    flag_pred = [r["flagged"] for r in rows]
    scores["Review flag"] = precision_recall_fscore_support(flag_true, flag_pred, average="binary", zero_division=0)[:3]
    known = [r for r in present if r["found"]]
    y_true, y_pred = [r["category"] for r in known], [r["pred_category"] for r in known]
    scores["Classification (macro)"] = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)[:3]

    print(f"Cases: {len(rows)} (present {len(present)}, absent {len(absent)}, conflicting {len(rows)-len(present)-len(absent)})")
    print(f"Extraction accuracy: {acc_ex:.2f}  (TP {tp}, wrong {wrong}, missed {missed}, invented {invented}, TN {tn})")
    print(f"Review flag accuracy: {accuracy_score(flag_true, flag_pred):.2f}")
    print(f"Classification accuracy: {accuracy_score(y_true, y_pred):.2f}")
    for name, (p, r, f1) in scores.items():
        print(f"{name:24s} precision {p:.2f}  recall {r:.2f}  F1 {f1:.2f}")
    print(classification_report(y_true, y_pred, zero_division=0))

    with (HERE / "validation_results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    x = range(len(scores))
    for i, metric in enumerate(["Precision", "Recall", "F1"]):
        plt.bar([n + (i - 1) * 0.27 for n in x], [s[i] for s in scores.values()], 0.27, label=metric)
    plt.xticks(list(x), list(scores))
    plt.ylim(0, 1.05)
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(HERE / "validation_metrics.png", dpi=200)

asyncio.run(main())