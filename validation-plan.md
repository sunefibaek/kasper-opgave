# Validation plan

Goal: replace the synthetic-only validation with a measured evaluation on real annual reports.
Gold data: `annual-reports/gold_labels.csv` (91 items, 4 reports).

## 0. Verify the gold labels (about 1 hour, before any run)
I read the values from the PDFs as text. A human has to confirm them.
- Open each PDF at `pdf_page` and confirm `true_value`. Page numbers are 1-based PDF pages.
- The three `ambiguous` net_debt/capex rows and Novo's net-debt sign need your decision. Fix `true_value` or `case` accordingly.
- Optional: a classmate labels 20 random rows independently. Report the agreement, which is a reliability check.

## 1. Fix the scripts (`validate_real.py`, `validate.py`)
1. `validate_real.py`: read `gold_labels.csv` (columns `report;split;key;true_value;unit;pdf_page;case;note`). Join on `(report, key)`.
   Report names must match `results/<name>.json`, so save results as `lego.json`, `vestas.json`, `novo.json`, `grundfos.json`.
2. Scoring rules:
   - `present`: correct only if value matches (tolerance 0.5%) **after** unit normalisation (bDKK -> mDKK) and with sign.
   - `absent`: correct only if `found=false`. A found value is an *invented* error.
   - `ambiguous`: correct if the review flag is set (the value is secondary).
3. Fix the flag truth: `needs_flag = (case != present) or (extraction wrong)`. This replaces `case != present` in `validate.py`.
4. Add grounding check (no labels needed): `evidence_quote` appears verbatim in the page text cited by `page`.
5. Add retrieval check: `pdf_page` is among the pages of the retrieved passages (needs the passages stored in `results/*.json`, which `build_val_set.py` already reads).
6. Output per-error-type counts (wrong unit, wrong year, wrong definition, table, invented, missed) to `validation_errors.csv`. Fill the error type by hand for each error.
7. Delete or rename `build_val_set.py`. Its "labels" are the app's own output and are not ground truth.

## 2. Run protocol
- **Dev** (`split=dev`: lego, vestas): run the app, read errors, improve prompts. Keep every prompt version (v1, v2...) and its score.
- **Test** (`split=test`: novo, grundfos): run **once**, after prompts are frozen. Report these numbers as the headline.
- Fix model, temperature/effort, top-k and chunk size. Record them in the report.
- Save each run's results folder under `runs/<date>-<promptversion>/`.

## 3. Metrics to report
| Level | Metrics |
|---|---|
| Retrieval | page hit-rate in top-k |
| Extraction | TP / wrong / missed / invented; precision, recall, F1, accuracy |
| Grounding | % quotes verbatim on the cited page |
| Review flag | precision, recall, F1 (positive = value is wrong, invented or ambiguous) |
| Classification | accuracy only (trivial truth; mention as a limitation) |
| Summary | manual check of about 10 sentences, no metric |
Break down by report, parameter group and error type. Put counts next to the percentages because n is small (about 90 items).

## 4. Interpretation (Lecture 11 and Hannigan)
- Data are not balanced: absent and ambiguous items are about 15%. Prefer F1 over accuracy.
- Precision matters most for extraction (a wrong value can be trusted without checking). Recall matters most for the flag (a missed error is the botshit case).
- Hannigan: extraction is the high-importance, partly verifiable step, so it was validated most heavily.

## 5. Write-up
Results table (dev v1, dev v2, test), one bar chart, a list of the 3 to 4 worst failures with page evidence, and a limitations paragraph. The limitations to include are the small n, only 4 large Danish listed or private groups, only numeric items, labelling by one person, and pdf text noise.

## Order of work
1. Verify labels (0)  2. Edit scripts (1)  3. Run dev with prompt v1  4. Improve to v2, rerun  5. Freeze, run test  6. Write section 3.
