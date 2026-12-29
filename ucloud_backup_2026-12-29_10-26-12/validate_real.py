"""validate_real.py - compares the app's saved results with values you look up in the PDF.
Run once to create real_labels.csv, fill in true_value, then run again. No API calls."""
import csv, json
from pathlib import Path

HERE = Path(__file__).parent
LABELS = HERE / "real_labels.csv"
findings = {(p.stem, f["key"]): f for p in (HERE / "results").glob("*.json")
            for f in json.loads(p.read_text(encoding="utf-8"))["findings"]}

if not LABELS.exists():
    with LABELS.open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["report", "key", "item", "unit_used_by_app", "true_value"])
        for (report, key), f in findings.items():
            writer.writerow([report, key, f["label"], f["extraction"]["unit"] or "", ""])
    raise SystemExit(f"Created {LABELS.name}. Fill in true_value and run again.")

tp = wrong = missed = invented = tn = 0
flags = []
text = LABELS.read_text(encoding="utf-8-sig")
delimiter = ";" if ";" in text.splitlines()[0] else ","
for row in csv.DictReader(text.splitlines(), delimiter=delimiter):
    truth = row["true_value"].strip().lower()
    if not truth:
        continue
    f = findings[(row["report"], row["key"])]
    found = f["extraction"]["found"]
    value = f["extraction"]["numeric_value"]
    if truth == "none":
        correct = not found
        invented += found
        tn += not found
    else:
        correct = found and value is not None and abs(value - float(truth.replace(",", "."))) < 0.01
        tp += correct
        wrong += found and not correct
        missed += not found
    flags.append((truth == "none" or not correct, f["status"] == "flag"))
    if not correct:
        print(f"ERROR {row['report']} / {row['item']}: app {value}, report {truth}")

def show(name, tp, fp, fn, tn):
    p = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * p * r / (p + r) if p + r else 0
    acc = (tp + tn) / (tp + fp + fn + tn) if flags else 0
    print(f"{name:12s} accuracy {acc:.2f}  precision {p:.2f}  recall {r:.2f}  F1 {f1:.2f}")

print(f"Labelled items: {len(flags)} (TP {tp}, wrong {wrong}, missed {missed}, invented {invented}, TN {tn})")
extraction_acc = (tp + tn) / len(flags) if flags else 0
p = tp / (tp + wrong + invented) if tp + wrong + invented else 0
r = tp / (tp + wrong + missed) if tp + wrong + missed else 0
print(f"Extraction   accuracy {extraction_acc:.2f}  precision {p:.2f}  recall {r:.2f}  F1 {2*p*r/(p+r) if p+r else 0:.2f}")
show("Review flag", sum(t and g for t, g in flags), sum(g and not t for t, g in flags),
     sum(t and not g for t, g in flags), sum(not t and not g for t, g in flags))