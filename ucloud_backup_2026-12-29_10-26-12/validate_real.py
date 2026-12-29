"""validate_real.py - scores saved app results (results/*.json) against annual-reports/gold_labels.csv.
No API calls. Usage: python validate_real.py [dev|test|all]   (default all)"""
import csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
GOLD = HERE.parent / "annual-reports" / "gold_labels.csv"
TOL = 0.005  # 0.5% relative tolerance
SCALE = {"mDKK": 1e6, "mEUR": 1e6}  # gold values in millions; other units are compared as-is
split = sys.argv[1] if len(sys.argv) > 1 else "all"
norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()
close = lambda a, b: abs(a - b) <= TOL * max(abs(b), 1e-9)

results = {}  # report name in gold file -> {key: finding}; matched by substring of the result file name
for p in (HERE / "results").glob("*.json"):
    for name in {r["report"] for r in csv.DictReader(GOLD.open(encoding="utf-8-sig"), delimiter=";")}:
        if name in p.stem.lower():
            results[name] = {f["key"]: f for f in json.loads(p.read_text(encoding="utf-8"))["findings"]}

rows = []
for g in csv.DictReader(GOLD.open(encoding="utf-8-sig"), delimiter=";"):
    if split != "all" and g["split"] != split:
        continue
    f = results.get(g["report"], {}).get(g["key"])
    if f is None:
        print(f"skipped (no result): {g['report']}/{g['key']}")
        continue
    ex = f["extraction"]
    found, flagged = ex["found"], f["status"] == "flag"
    value_ok = False
    if found and g["true_value"] != "none":
        truth = float(g["true_value"])
        cands = [ex["numeric_value"], f["normalized_value"]]
        want = [truth, truth * SCALE.get(g["unit"], 1)]
        sign = (lambda x: abs(x)) if g["key"] == "capex" else (lambda x: x)  # capex sign is a convention
        value_ok = any(c is not None and close(sign(c), sign(w)) for c in cands for w in want)
    passages = f["passages"]
    page_text = " ".join(norm(p["text"]) for p in passages if p["page"] == ex["page"])
    rows.append({
        **{k: g[k] for k in ("report", "split", "key", "case", "true_value")},
        "predicted": ex["numeric_value"], "unit": ex["unit"], "found": found, "flagged": flagged,
        "value_ok": value_ok,
        "retrieved": int(g["pdf_page"]) in {p["page"] for p in passages} if g["case"] == "present" else "",
        "grounded": bool(found and ex["evidence_quote"] and norm(ex["evidence_quote"]) in page_text),
    })

def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    return p, r, 2 * p * r / (p + r) if p + r else 0

def report(title, rs):
    present = [r for r in rs if r["case"] == "present"]
    absent = [r for r in rs if r["case"] == "absent"]
    amb = [r for r in rs if r["case"] == "ambiguous"]
    tp = sum(r["found"] and r["value_ok"] for r in present)
    wrong = sum(r["found"] and not r["value_ok"] for r in present)
    missed = sum(not r["found"] for r in present)
    invented = sum(r["found"] for r in absent)
    tn = len(absent) - invented
    p, r_, f1 = prf(tp, wrong + invented, missed)  # a wrong value is both a false positive and a miss
    acc = (tp + tn) / max(len(present) + len(absent), 1)
    # review flag: positive = value that must be reviewed (wrong, invented, or ambiguous). Only found values can be wrong.
    found = [r for r in present + absent + amb if r["found"]]
    needs = lambda r: r["case"] != "present" or not r["value_ok"]
    ftp = sum(needs(r) and r["flagged"] for r in found)
    ffp = sum(not needs(r) and r["flagged"] for r in found)
    ffn = sum(needs(r) and not r["flagged"] for r in found)
    fp_, fr, ff = prf(ftp, ffp, ffn)
    hit = [r["retrieved"] for r in present]
    gr = [r["grounded"] for r in rs if r["found"]]
    print(f"\n== {title}: {len(rs)} items (present {len(present)}, absent {len(absent)}, ambiguous {len(amb)})")
    print(f"Extraction  TP {tp}, wrong {wrong}, missed {missed}, invented {invented}, TN {tn}")
    print(f"            accuracy {acc:.2f}  precision {p:.2f}  recall {r_:.2f}  F1 {f1:.2f}")
    print(f"Review flag (on {len(found)} found values) precision {fp_:.2f}  recall {fr:.2f}  F1 {ff:.2f}  (errors not flagged: {ffn})")
    print(f"Retrieval hit-rate {sum(hit)/max(len(hit),1):.2f}   Quote grounded on cited page {sum(gr)/max(len(gr),1):.2f}")

report(f"ALL ({split})", rows)
for name in sorted({r["report"] for r in rows}):
    report(name, [r for r in rows if r["report"] == name])

out = HERE / "validation_real_results.csv"
with out.open("w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) + ["error_type"], delimiter=";")
    w.writeheader()
    for r in rows:  # error_type is filled in by hand (unit/year/definition/table/invented/missed)
        w.writerow({**r, "error_type": ""})
print(f"\nWrote {out.name}. Fill error_type by hand for rows where value_ok is False.")
