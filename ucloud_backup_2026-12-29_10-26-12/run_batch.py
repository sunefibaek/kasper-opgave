"""run_batch.py - runs the app on the gold-label reports so validate_real.py can score them.
Usage: python run_batch.py [dev|test|all] [tag]     e.g. python run_batch.py dev v1
Resumable: a report is skipped if results/ already holds every gold key for it.
Afterwards results are copied to runs/<tag>/ together with the settings used."""
import asyncio, csv, json, shutil, sys, time
from pathlib import Path
import core_functionality as core

HERE = Path(__file__).parent
PDFS = HERE.parent / "annual-reports"
GOLD = PDFS / "gold_labels.csv"
FILES = {"lego": "The_LEGO_Group_2025_Annual_Report.pdf", "vestas": "vestas-annual-report-2025-1.pdf",
         "novo": "novo-nordisk-annual-report-2025.pdf", "grundfos": "Grundfos-Annual-Report-2025.pdf"}
split = sys.argv[1] if len(sys.argv) > 1 else "all"
tag = sys.argv[2] if len(sys.argv) > 2 else time.strftime("%Y%m%d-%H%M")

keys = {}  # report -> [parameter keys in the gold file]
for g in csv.DictReader(GOLD.open(encoding="utf-8-sig"), delimiter=";"):
    if split in ("all", g["split"]):
        keys.setdefault(g["report"], []).append(g["key"])

async def main():
    for report, ks in keys.items():
        pdf = PDFS / FILES[report]
        old = core.load_report(pdf.name)
        if old and set(ks) <= {f.key for f in old.findings}:
            print(f"[{report}] already complete, skipping")
            continue
        t = time.time()
        await core.analyze_report(pdf, ks, on_progress=lambda m, r=report: print(f"[{r}] {m}", flush=True))
        print(f"[{report}] done in {time.time() - t:.0f}s", flush=True)

asyncio.run(main())

out = HERE / "runs" / tag
out.mkdir(parents=True, exist_ok=True)
for report in keys:
    src = core.RESULTS_DIR / f"{Path(FILES[report]).stem}.json"
    if src.exists():
        shutil.copy(src, out / src.name)
(out / "settings.json").write_text(json.dumps({
    "model": core.MODEL, "embedding_model": core.EMBEDDING_MODEL, "top_k": core.TOP_K,
    "chunk_size": core.CHUNK_SIZE, "chunk_overlap": core.CHUNK_OVERLAP, "split": split,
    "extraction_prompt": core.EXTRACTION_INSTRUCTIONS}, indent=2), encoding="utf-8")
print(f"Saved a copy to {out}. Now run: python validate_real.py {split}")
