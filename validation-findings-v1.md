# Validation findings, prompt v1 (dev split: LEGO and Vestas)

Setup: `gemma4:26b` via Ollama, `bge-m3` embeddings, top-k 5, 45 gold items (39 present, 4 absent, 2 ambiguous). Scored with `validate_real.py`. Raw results are in `ucloud_backup_2026-12-29_10-26-12/runs/v1/` and `validation_real_results.csv`.

## Findings
- **Extraction is weak.** Precision 0.34, recall 0.61, F1 0.44 (11 correct, 21 wrong, 7 missed). Vestas (F1 0.33) is worse than LEGO (F1 0.54).
- **The review flag works.** Recall 0.96, precision 0.73. Only 1 of 34 returned values was wrong and unflagged (Vestas cash: 171 instead of 4,384). The human-in-the-loop design catches most errors, but it relies on the analyst because most values need review.
- **No hallucinated values.** All 4 absent items were left empty. Failures are wrong picks, not inventions.
- **Retrieval is a bottleneck.** The correct page was among the top 5 for 69% of items (LEGO 79%, Vestas 60%).
- **Quote grounding is low (21%).** The model's quotes rarely match the page text verbatim, so the automatic quote check flags correct values too.

## Likely causes
1. **Flattened tables.** `pdfminer` outputs table cells one per line, so row labels and numbers lose alignment. The model then picks a neighbouring number: Vestas total assets 16,836 is total current assets; total liabilities 9,270 is contract liabilities.
2. **Wrong statement.** LEGO revenue (16,518) and operating profit (242) came from the parent-company statement, not the group statement.
3. **Missing numeric value.** Some findings have `found=true` and a unit but an empty `numeric_value` (for example Vestas revenue, EPS, dividend).
4. **Retrieval.** Pages with highlights tables are not always ranked in the top 5, and short numeric tables embed poorly.

## Potential fixes (prompt v2)
- Extract tables with `pdfplumber` (or layout-preserving text) so rows keep their labels, and format them as `label | 2025 | 2024`.
- Retrieve more: raise top-k and add a keyword boost for the item name, or a second query using the item label.
- Prompt: require the exact row label in the quote, prefer the consolidated/group statement, and always fill `numeric_value` when `value_text` is set.
- Relax the quote check to compare numbers and the row label, not the whole string, or validate against the cited page rather than the retrieved chunks.
- Add deterministic cross-checks (for example equity + liabilities = total assets) to flag wrong picks.

Next: implement the changes, rerun dev as v2, compare with v1, then run the test split once.
