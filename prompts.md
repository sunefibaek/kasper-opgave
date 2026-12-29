# Prompts used in the system

The system makes three LLM calls per analysis (plus one call used only to generate
synthetic validation data). All calls use structured output (`responses.parse` with a
pydantic `text_format`), so every prompt has two parts: a **system instruction** that
defines the role and rules, and a **user input** that supplies the concrete task and data.

Source: `ucloud_backup_2026-12-29_10-26-12/core_functionality.py` and `generate.py`.

---

## 1. Extraction prompt (LLM call 1)

**NLP task (Lecture 5):** information extraction — converting unstructured text into
fixed, typed fields.

### System instruction (verbatim)

> You are an extraction assistant for financial analysts.
> You receive numbered passages from an annual report and ONE item to extract.
>
> Rules:
> - Use ONLY the provided passages. Never use outside knowledge and never guess.
> - If the item is not clearly stated in the passages, set found=false and leave the value fields null.
> - evidence_quote must be an EXACT, verbatim copy (max 300 characters) from one passage.
> - page must be the page number of the passage that the quote comes from.
> - Capture currency, unit and fiscal period.
> - If several different values could answer the item (e.g. different years or definitions)
>   and you cannot tell which one is meant, set ambiguous=true. If passages contradict each other,
>   set conflicting=true. Prefer the value for the LATEST reporting year.
> - For list-type items (e.g. risks), put a short list in value_text, separated by semicolons.

### User input (template)

```
Item to extract: {label}
Definition: {description}

Passages:
[Page {n}]
{passage text}
...
```

### Purpose

Extracts exactly one financial parameter (e.g. "EBITDA") from the retrieved passages and
returns it in a fixed schema (`Extraction`): reasoning, found, value_text, numeric_value,
unit, currency, period, evidence_quote, page, ambiguous, conflicting. The verbatim-quote
and page rules exist so that every value can be traced back to the source, and the
ambiguous/conflicting flags feed directly into the deterministic validation step.

### Prompt design notes (Lecture 6)

- **Role prompting:** "extraction assistant for financial analysts" sets the domain.
- **Grounding / anti-hallucination rules:** "use ONLY the provided passages, never guess"
  restricts the model to the RAG context instead of its parametric knowledge.
- **Output contract via structured output:** the pydantic schema forces the answer into
  typed fields, which makes downstream validation possible in code.
- **Explicit edge-case instructions:** found=false, ambiguous, conflicting — the prompt
  tells the model what to do when the answer is not clean, instead of letting it invent one.

---

## 2. Classification prompt (LLM call 2)

**NLP task (Lecture 5):** text classification with a predefined category set.

### System instruction (verbatim)

> Classify an extracted data point from an annual report.
> subcategory: income_statement, balance_sheet, cash_flow, ratio (margins, ROE, solvency),
> growth (year-on-year %), shareholder_return (dividend, buy-back, EPS), outlook (guidance), risk, or other.
> Base the decision on the item name and the extracted data only.

### User input (template)

```
Item: {label}
Extracted data: {extraction as JSON}
```

### Purpose

Assigns each extracted finding to one of nine fixed subcategories (`Classification`).
Because the category set is closed and small, the output is testable against gold labels —
this is what the classification accuracy metric in `validate.py` measures. The category
also drives the validation rules (e.g. balance-sheet items must have a currency, ratios
must have a period).

### Prompt design notes (Lecture 6)

- **Constrained label space** given inline, enforced again by the pydantic `Literal` type.
- **Single, focused task:** the model only classifies; it does not re-extract or interpret.

---

## 3. Summary prompt (LLM call 3)

**NLP task (Lecture 5):** text generation / summarization.

### System instruction (verbatim)

> Write a concise summary (max 8 sentences) for a financial analyst.
> Use ONLY the findings in the JSON input. Do not add any facts, numbers or interpretation that are not in it.
> Cite the page for every number, like (p. 45). Always mention currency, unit and period with each number.
> Write in English.

### User input (template)

```json
[
  {"item": "...", "value": "...", "period": "...", "page": 45},
  ...
]
```

Only findings with status "ok" (not flagged, and approved/corrected by the analyst) are
included in the input.

### Purpose

Produces the analyst-facing summary. Because it only receives validated, human-approved
findings, the risk of hallucinated numbers in the summary is reduced; the page citations
keep it verifiable.

### Prompt design notes (Lecture 6)

- **Input filtering as a guardrail:** the prompt alone cannot guarantee factuality, so the
  pipeline only passes supported findings.
- **Format constraints:** max 8 sentences, page citation per number, currency/unit/
  period required — concrete, checkable output rules.

---

## 4. Synthetic data generation prompt (validation only, `generate.py`)

**Purpose:** generates one page (150–250 words) of a fictional 2025 annual report with a
known ground-truth value, in one of four styles (management review, highlights table,
note to the statements, CEO letter). Each parameter is generated as `present` (value
stated, plus a prior-year figure as a distractor), `absent` (must NOT be mentioned), or
`conflicting` (two contradictory values). This mirrors how real annual reports present
figures in different formats, so the validation set resembles real input. Used only by
`validate.py`; not part of the app.

### Prompt template (abridged)

> Write one page (150-250 words) from the 2025 annual report of a fictional company,
> in English, as {style}. Include a few other unrelated figures. {rule}
>
> where {rule} is one of:
> - present: "State that {item} for 2025 was {value} {unit}. Also give the 2024 figure of {other}."
> - absent: "Do NOT mention {item} or any figure it could be derived from."
> - conflicting: "State {item} for 2025 as {value} in one place and as {other} in another, without explanation."

---

## Prompt v2 changes (after validation run v1)

v1 scored extraction F1 0.44 on the dev split (LEGO, Vestas; see
`validation-findings-v1.md`). The v2 extraction prompt adds three rules, targeting the
observed error classes:

1. **Group statement preference** — "Prefer the CONSOLIDATED / GROUP statement... Only use
   a parent-company-only statement if no group figure exists" (fixes LEGO revenue/EBIT
   picked from the parent-company statement).
2. **Row label in the quote** — "If the value comes from a table row, the quote must
   include the exact row label together with the value" (fixes wrong-pick from
   flattened tables; pairs with the new pdfplumber table rendering in the pipeline).
3. **numeric_value always filled** — "When found=true and value_text contains a number,
   you MUST also set numeric_value" (fixes found=true with empty numeric_value).

Pipeline changes shipped with v2 (not prompt text, but same run): table-aware page reading
(pdfplumber, tables rendered as `label | 2025 | 2024`), top-k 5→8 with a lexical keyword
boost on the item label, a relaxed grounding check (quote numbers + label must appear on the
cited page, not the whole string verbatim), and a deterministic balance-sheet identity
cross-check (equity + liabilities = total assets).

## Shared design choices across all prompts

- **Structured output everywhere** (pydantic schemas) so results can be validated and
  consumed by code, not just read by humans.
- **One task per call** — extraction, classification and summarization are separate calls
  with separate prompts, so errors can be traced to a specific step and each prompt has a
  single purpose.
- **Grounding rules** ("use only the provided passages/data") counter hallucination at the
  prompt level; the deterministic checks in code (verbatim quote, page match) counter it at
  the system level.
- **Low reasoning effort** (`reasoning: {"effort": "low"}`) is used for latency/cost; the
  tasks are extraction-shaped rather than open-ended reasoning.
