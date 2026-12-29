# Validation findings, prompt/pipeline v2 (dev split: LEGO and Vestas)

Same setup as v1 (`gemma4:26b`, `bge-m3`, 45 gold items), but top-k 8, hybrid retrieval, table-aware reading (pdfplumber), the v2 extraction prompt, a relaxed quote check and a balance-sheet cross-check. Results: `ucloud_backup_2026-12-29_10-26-12/runs/v2/`.

| Metric | v1 | v2 |
|---|---|---|
| Correct / wrong / missed / invented | 11 / 21 / 7 / 0 | 15 / 19 / 5 / 1 |
| Extraction precision / recall / F1 | 0.34 / 0.61 / 0.44 | 0.43 / 0.75 / 0.55 |
| Retrieval hit-rate | 0.69 | 0.79 |
| Review flag precision / recall | 0.73 / 0.96 | 0.62 / 0.23 |
| Wrong values not flagged | 1 | 17 |
| Run time (LEGO + Vestas) | about 12 min | about 73 min |

## Findings
- **Extraction improved** (F1 0.44 to 0.55; LEGO recall 0.90). LEGO revenue and operating profit no longer come from the parent-company statement.
- **The review flag got much worse.** 17 wrong values passed as OK, for example Vestas operating profit 190 (true 1,015), Vestas cash 2.4 (true 4,384), LEGO gross margin 12 (true 67.8).
- **One invented value:** LEGO EBITDA 25,277, not flagged. EBITDA is not reported by LEGO.
- **Why the flag degraded:** the relaxed grounding check only needs the quote's numbers to be somewhere on the cited page, so a number from a wrong row or column passes. The v1 check was strict and flagged almost everything, so its high recall was partly an artefact of the high error rate.
- **Speed:** pdfplumber table detection made Vestas 10x slower (3,660 s vs 409 s). Cached after the first run.
- The balance-sheet cross-check rarely fires: it needs equity, liabilities and total assets all extracted and numeric.

## Suggested fixes (v3, not yet implemented)
1. Tighten grounding: require the item's row label and the number on the same line of the cited page; remove the "any content word" shortcut.
2. Add a presence check: flag any value whose number is not found next to the item's label in the retrieved text (should catch the invented EBITDA).
3. Add more cross-checks: margin = profit / revenue, free cash flow = operating cash flow + investing cash flow.
4. Limit pdfplumber to pages that look like financial statements (keywords such as "balance sheet", "income statement") or cache the table text.
5. Then rerun dev as v3, compare v1/v2/v3, freeze, and run the test split (Novo, Grundfos) once.

Note for the report: improving extraction alone is not enough. The review flag is the main safeguard against botshit, so its recall is the metric to protect.
