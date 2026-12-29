import asyncio
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Literal

import numpy as np
import pdfplumber
from openai import AsyncOpenAI
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer
from pydantic import BaseModel


# Local Ollama via its OpenAI-compatible API. Override with environment variables.
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/v1")
MODEL = os.getenv("OLLAMA_MODEL", "gemma4:26b")
EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "bge-m3")

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
CACHE_DIR = BASE_DIR / "cache"
RESULTS_DIR = BASE_DIR / "results"
for _d in (UPLOAD_DIR, CACHE_DIR, RESULTS_DIR):
    _d.mkdir(exist_ok=True)

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
TOP_K = 8  # v2: raised from 5 — retrieval hit-rate was only 69% at top-5
KEYWORD_BOOST = 0.15  # v2: weight of the lexical (label/keyword) overlap score
MAX_PARALLEL = 2  # ponytail: local GPU, raise if Ollama has spare capacity

_client: AsyncOpenAI | None = None


async def _parse(instructions: str, user_input: str, schema):
    """One structured-output call; Ollama enforces the pydantic JSON schema."""
    resp = await get_client().chat.completions.parse(
        model=MODEL,
        temperature=0,
        reasoning_effort="none",  # Gemma 4 "thinks" by default and can burn the whole token budget; the schema has its own reasoning field
        messages=[{"role": "system", "content": instructions}, {"role": "user", "content": user_input}],
        response_format=schema,
    )
    parsed = resp.choices[0].message.parsed
    if parsed is None:
        raise ValueError(f"Model returned no valid {schema.__name__}: {resp.choices[0].message.content!r}")
    return parsed


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(base_url=OLLAMA_URL, api_key="ollama", timeout=600)
    return _client





GROUP_LABELS: dict[str, str] = {
    "income": "Income statement",
    "balance": "Balance sheet",
    "cashflow": "Cash flow",
    "ratios": "Ratios and growth",
    "shareholder": "Shareholders and outlook",
}

_PERIOD = "for the latest reporting year, with currency, unit (e.g. million) and fiscal period."

PARAMETERS: dict[str, dict[str, str]] = {

    "revenue": {"group": "income", "label": "Revenue",
                "description": "Total group revenue / net sales " + _PERIOD},
    "gross_profit": {"group": "income", "label": "Gross profit",
                     "description": "Gross profit " + _PERIOD},
    "ebitda": {"group": "income", "label": "EBITDA",
               "description": "EBITDA (earnings before interest, taxes, depreciation and amortisation; "
            "also reported as operating profit before depreciation and amortisation or "
            "EBITDA before special items) " + _PERIOD},
    "operating_profit": {"group": "income", "label": "Operating profit (EBIT)",
                         "description": "Operating profit / EBIT " + _PERIOD},
    "profit_before_tax": {"group": "income", "label": "Profit before tax",
                          "description": "Profit before tax " + _PERIOD},
    "net_profit": {"group": "income", "label": "Net profit",
                   "description": "Net profit / profit for the year, state if it is attributable to shareholders " + _PERIOD},
    "financial_items": {"group": "income", "label": "Net financial items",
                        "description": "Net financial items (financial income minus financial expenses) " + _PERIOD},
    "rd_costs": {"group": "income", "label": "R&D costs",
                 "description": "Research and development costs expensed " + _PERIOD},

    "total_assets": {"group": "balance", "label": "Total assets",
                     "description": "Total assets at the balance sheet date, with currency, unit and date."},
    "equity": {"group": "balance", "label": "Equity",
               "description": "Total equity at the balance sheet date, with currency, unit and date."},
    "total_liabilities": {"group": "balance", "label": "Total liabilities",
                          "description": "Total liabilities at the balance sheet date, with currency, unit and date."},
    "cash": {"group": "balance", "label": "Cash and cash equivalents",
             "description": "Cash and cash equivalents at the balance sheet date, with currency, unit and date."},
    "net_debt": {"group": "balance", "label": "Net interest-bearing debt",
                 "description": "Net interest-bearing debt / net debt at the balance sheet date, with currency, unit and date."},
    "inventories": {"group": "balance", "label": "Inventories",
                    "description": "Inventories at the balance sheet date, with currency, unit and date."},

    "cf_operating": {"group": "cashflow", "label": "Operating cash flow",
                     "description": "Cash flow from operating activities " + _PERIOD},
    "cf_investing": {"group": "cashflow", "label": "Investing cash flow",
                     "description": "Cash flow from investing activities " + _PERIOD},
    "capex": {"group": "cashflow", "label": "CAPEX",
              "description": "Capital expenditure / investments in property, plant and equipment " + _PERIOD},
    "free_cash_flow": {"group": "cashflow", "label": "Free cash flow",
                       "description": "Free cash flow, state the company's own definition " + _PERIOD},

    "revenue_growth": {"group": "ratios", "label": "Revenue growth",
                       "description": "Revenue growth compared with the previous year, in percent, "
                                      "and which two periods are compared."},
    "profit_growth": {"group": "ratios", "label": "Net profit growth",
                      "description": "Growth in net profit compared with the previous year, in percent, "
                                     "and which two periods are compared."},
    "gross_margin": {"group": "ratios", "label": "Gross margin",
                     "description": "Gross margin in percent for the latest reporting year."},
    "ebit_margin": {"group": "ratios", "label": "EBIT margin",
                    "description": "Operating profit margin / EBIT margin in percent for the latest reporting year "
            "(also reported as EBIT in % of revenue or operating margin). "
            "Do not confuse with gross margin or EBITDA margin."},
    "roe": {"group": "ratios", "label": "Return on equity (ROE)",
            "description": "Return on equity in percent for the latest reporting year."},
    "equity_ratio": {"group": "ratios", "label": "Equity ratio",
                     "description": "Equity ratio / solvency ratio in percent at the balance sheet date."},
    "eps": {"group": "ratios", "label": "Earnings per share (EPS)",
            "description": "Earnings per share (EPS), with currency and fiscal period."},

    "dividend": {"group": "shareholder", "label": "Dividend",
                 "description": "Proposed or paid dividend (total and/or per share), with currency and fiscal period."},
    "buyback": {"group": "shareholder", "label": "Share buy-back",
                "description": "Share buy-back programme size or amount executed, with currency and period."},
    "employees": {"group": "shareholder", "label": "Number of employees",
                  "description": "Average or year-end number of employees, and which of the two it is."},
    "guidance": {"group": "shareholder", "label": "Outlook",
                 "description": "The company's financial guidance / outlook for the coming year "
                                "(e.g. expected revenue growth or operating profit), with period."},
    "key_financial_risks": {"group": "shareholder", "label": "Financial risks",
                            "description": "The most significant financial risks reported (e.g. currency, interest rate, "
                                           "credit, liquidity). Separate by semicolons."},

}


DEFAULT_SELECTED = ["revenue", "operating_profit", "net_profit", "revenue_growth", "equity_ratio"]





class Extraction(BaseModel):
    reasoning: str
    found: bool
    value_text: str | None
    numeric_value: float | None
    unit: str | None
    currency: str | None
    period: str | None
    evidence_quote: str | None
    page: int | None
    ambiguous: bool
    conflicting: bool


class Classification(BaseModel):
    subcategory: Literal[
        "income_statement", "balance_sheet", "cash_flow", "ratio", "growth",
        "shareholder_return", "outlook", "risk", "other"
    ]
    rationale: str


class Summary(BaseModel):
    summary: str


class Finding(BaseModel):
    key: str
    label: str
    extraction: Extraction
    classification: Classification
    normalized_value: float | None = None
    normalized_unit: str | None = None
    status: Literal["ok", "flag"] = "flag"
    flag_reasons: list[str] = []
    passages: list[dict] = []
    review: Literal["pending", "approved", "corrected"] = "pending"
    corrected_value: str | None = None


class Report(BaseModel):
    file_name: str
    n_pages: int
    findings: list[Finding] = []
    summary: str = ""





def _format_tables(pdf_page) -> str:
    """v2: render detected tables as 'label | col1 | col2 ...' lines so row labels
    keep their alignment with the numbers (pdfminer flattens cells one per line)."""
    lines = []
    try:
        tables = pdf_page.extract_tables() or []
    except Exception:
        return ""
    for table in tables:
        rows = [[(c or "").replace("\n", " ").strip() for c in row] for row in table if row]
        if not rows:
            continue
        width = max(len(r) for r in rows)
        for r in rows:
            r += [""] * (width - len(r))
            line = " | ".join(r).strip(" |")
            if line.strip():
                lines.append(line)
    return "\n".join(lines)


def _read_pdf_pages(path: Path) -> list[dict]:
    pages = []
    with pdfplumber.open(str(path)) as pdf:
        table_pages = {i + 1: _format_tables(p) for i, p in enumerate(pdf.pages)}
    for i, layout in enumerate(extract_pages(str(path)), start=1):
        text = "".join(el.get_text() for el in layout if isinstance(el, LTTextContainer))
        tables = table_pages.get(i, "")
        if tables:
            text = (text + "\n[Tables on this page]\n" + tables) if text.strip() else tables
        pages.append({"page": i, "text": text.strip()})
    return pages


def _chunk_pages(pages: list[dict]) -> list[dict]:
    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP
    for p in pages:
        text = p["text"]
        if not text:
            continue
        for start in range(0, len(text), step):
            piece = text[start:start + CHUNK_SIZE]
            if len(piece.strip()) > 50:
                chunks.append({"id": len(chunks), "page": p["page"], "text": piece})
    return chunks


async def _embed(texts: list[str]) -> np.ndarray:
    vectors = []
    for i in range(0, len(texts), 100):
        resp = await get_client().embeddings.create(model=EMBEDDING_MODEL, input=texts[i:i + 100])
        vectors.extend(d.embedding for d in resp.data)
    arr = np.array(vectors, dtype=np.float32)
    return arr / np.linalg.norm(arr, axis=1, keepdims=True)


async def prepare_report(pdf_path: Path, on_progress=None) -> tuple[list[dict], np.ndarray, int]:
    digest = hashlib.md5(pdf_path.read_bytes()).hexdigest()
    cache_file = CACHE_DIR / f"{digest}-{EMBEDDING_MODEL.replace(':', '_')}-reader2.json"  # v2: table-aware reader
    if cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        vectors = np.array(cached["vectors"], dtype=np.float32)
        return cached["chunks"], vectors, cached["n_pages"]

    if on_progress:
        on_progress("Reading the PDF page by page ...")
    pages = await asyncio.to_thread(_read_pdf_pages, pdf_path)
    chunks = _chunk_pages(pages)
    if not chunks:
        raise ValueError("No text found in the PDF (scanned document?). Try a PDF with selectable text.")
    if on_progress:
        on_progress(f"Embedding {len(chunks)} text chunks ...")
    vectors = await _embed([c["text"] for c in chunks])
    cache_file.write_text(
        json.dumps({"chunks": chunks, "vectors": vectors.tolist(), "n_pages": len(pages)}),
        encoding="utf-8",
    )
    return chunks, vectors, len(pages)


_STOPWORDS = {"the", "a", "an", "of", "and", "or", "for", "to", "in", "at", "with", "by", "from", "on", "is", "are"}


def _keyword_score(query_text: str, chunk_text: str) -> float:
    q_tokens = {t for t in re.findall(r"[a-z]{3,}", query_text.lower()) if t not in _STOPWORDS}
    if not q_tokens:
        return 0.0
    c_tokens = set(re.findall(r"[a-z]{3,}", chunk_text.lower()))
    return len(q_tokens & c_tokens) / len(q_tokens)


def _retrieve(query_vec: np.ndarray, chunks: list[dict], vectors: np.ndarray,
              k: int = TOP_K, query_text: str = "") -> list[dict]:
    """v2: hybrid retrieval — embedding cosine + lexical overlap boost on the item
    label/description, so short numeric tables rank better."""
    scores = vectors @ query_vec
    if query_text:
        for i, c in enumerate(chunks):
            scores[i] += KEYWORD_BOOST * _keyword_score(query_text, c["text"])
    top = np.argsort(scores)[::-1][:k]
    return [chunks[i] for i in top]





EXTRACTION_INSTRUCTIONS = """You are an extraction assistant for financial analysts.
You receive numbered passages from an annual report and ONE item to extract.

Rules:
- Use ONLY the provided passages. Never use outside knowledge and never guess.
- If the item is not clearly stated in the passages, set found=false and leave the value fields null.
- evidence_quote must be an EXACT, verbatim copy (max 300 characters) from one passage.
  If the value comes from a table row, the quote must include the exact row label together with the value.
- page must be the page number of the passage that the quote comes from.
- Capture currency, unit and fiscal period.
- Prefer the CONSOLIDATED / GROUP statement (e.g. "consolidated income statement", "group revenue").
  Only use a parent-company-only statement if no group figure exists; say which one you used in reasoning.
- When found=true and value_text contains a number, you MUST also set numeric_value to that plain
  number (no thousand separators, no currency). Never leave numeric_value null when a value is stated.
- If several different values could answer the item (e.g. different years or definitions)
  and you cannot tell which one is meant, set ambiguous=true. If passages contradict each other,
  set conflicting=true. Prefer the value for the LATEST reporting year.
- For list-type items (e.g. risks), put a short list in value_text, separated by semicolons."""


async def _extract(label: str, description: str, passages: list[dict]) -> Extraction:
    context = "\n\n".join(f"[Page {p['page']}]\n{p['text']}" for p in passages)
    return await _parse(
        EXTRACTION_INSTRUCTIONS,
        f"Item to extract: {label}\nDefinition: {description}\n\nPassages:\n{context}",
        Extraction,
    )





CLASSIFICATION_INSTRUCTIONS = """Classify an extracted data point from an annual report.
subcategory: income_statement, balance_sheet, cash_flow, ratio (margins, ROE, solvency),
growth (year-on-year %), shareholder_return (dividend, buy-back, EPS), outlook (guidance), risk, or other.
Base the decision on the item name and the extracted data only."""


async def _classify(label: str, extraction: Extraction) -> Classification:
    return await _parse(
        CLASSIFICATION_INSTRUCTIONS,
        f"Item: {label}\nExtracted data: {extraction.model_dump_json()}",
        Classification,
    )





_MULTIPLIERS = [
    (("mia", "milliard", "billion", "bn"), 1e9),
    (("mio", "million", "mn"), 1e6),
    (("tusind", "thousand"), 1e3),
]


_BARE = {1e9: "b", 1e6: "m", 1e3: "k"}  # single-letter units such as "mDKK" or "m"


def normalize(extraction: Extraction) -> tuple[float | None, str | None]:
    if extraction.numeric_value is None:
        return None, None
    unit = (extraction.unit or "").lower()
    value = extraction.numeric_value
    bare = re.sub(r"dkk|eur|usd|kr|[\s.]", "", unit)  # "mDKK" -> "m", "bn EUR" -> "bn"
    for keys, mult in _MULTIPLIERS:
        if any(k in unit for k in keys) or bare == _BARE[mult]:
            value *= mult
            break
    if extraction.currency:
        return value, extraction.currency.upper()
    if "%" in unit:
        return extraction.numeric_value, "%"
    return value, extraction.unit


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def validate_finding(key: str, ex: Extraction, cl: Classification, passages: list[dict]) -> list[str]:
    reasons: list[str] = []
    if not ex.found:
        return ["Not found in the retrieved passages"]
    if ex.ambiguous:
        reasons.append("Ambiguous: several possible interpretations")
    if ex.conflicting:
        reasons.append("Conflicting values in the report")


    if not ex.evidence_quote or ex.page is None:
        reasons.append("Missing quote or page number")
    else:
        # v2: grounding is checked on the CITED page and compares the numbers and a
        # content word of the quote, not the whole string verbatim — small models
        # paraphrase quotes, which made the old check flag correct values.
        same_page = " ".join(_norm(p["text"]) for p in passages if p["page"] == ex.page)
        digits = lambda t: re.sub(r"[^0-9]", "", t)
        quote_nums = [n for n in re.findall(r"\d[\d.,]*", ex.evidence_quote) if digits(n)]
        page_digits = digits(same_page)
        nums_ok = all(digits(n) in page_digits for n in quote_nums) if quote_nums else True
        q_word = next((w for w in re.findall(r"[a-z]{4,}", _norm(ex.evidence_quote)) if w not in _STOPWORDS), "")
        word_ok = (not q_word) or (q_word in _norm(same_page))
        if not same_page:
            reasons.append("Cited page not among the retrieved passages")
        elif not nums_ok or not word_ok:
            reasons.append("Quote numbers/label not found on the cited page (possible hallucination)")


    amount_types = ("income_statement", "balance_sheet", "cash_flow")
    numeric_types = amount_types + ("ratio", "growth", "shareholder_return")
    if cl.subcategory in numeric_types and ex.numeric_value is None:
        reasons.append("Missing numeric value")
    if cl.subcategory in amount_types + ("ratio", "growth") and not ex.period:
        reasons.append("Missing reporting period/date")
    if cl.subcategory in amount_types and not ex.currency:
        reasons.append("Missing currency")
    return reasons





def _cross_check(findings: list[Finding]) -> None:
    """v2: deterministic accounting identities. If the balance-sheet trio was extracted,
    equity + total liabilities must equal total assets within 1%; violations flag all
    three findings (catches the 'picked a neighbouring table row' error class)."""
    by_key = {f.key: f for f in findings if f.extraction.found and f.normalized_value is not None}
    trio = [by_key[k] for k in ("equity", "total_liabilities", "total_assets") if k in by_key]
    if len(trio) == 3:
        eq, liab, assets = (f.normalized_value for f in trio)
        if assets and abs(eq + liab - assets) > 0.01 * abs(assets):
            for f in trio:
                f.flag_reasons.append(
                    f"Balance-sheet identity violated: equity {eq:,.0f} + liabilities {liab:,.0f} "
                    f"!= total assets {assets:,.0f}"
                )
                f.status = "flag"


SUMMARY_INSTRUCTIONS = """Write a concise summary (max 8 sentences) for a financial analyst.
Use ONLY the findings in the JSON input. Do not add any facts, numbers or interpretation that are not in it.
Cite the page for every number, like (p. 45). Always mention currency, unit and period with each number.
Write in English."""


async def _summarize(findings: list[Finding]) -> str:
    supported = [
        {
            "item": f.label,
            "value": f.corrected_value or f.extraction.value_text,
            "period": f.extraction.period,
            "page": f.extraction.page,
        }
        for f in findings if f.status == "ok"
    ]
    if not supported:
        return "No finding could be documented unambiguously - see the flagged findings."
    return (await _parse(SUMMARY_INSTRUCTIONS, json.dumps(supported, ensure_ascii=False), Summary)).summary





async def analyze_report(
    pdf_path: Path,
    parameter_keys: list[str],
    custom_question: str = "",
    on_progress=None,
) -> Report:
    chunks, vectors, n_pages = await prepare_report(pdf_path, on_progress)


    items: list[tuple[str, str, str]] = [
        (k, PARAMETERS[k]["label"], PARAMETERS[k]["description"]) for k in parameter_keys
    ]
    if custom_question.strip():
        items.append(("custom", custom_question.strip(), custom_question.strip()))
    if not items:
        raise ValueError("Select at least one parameter or write a question.")

    if on_progress:
        on_progress("Retrieving relevant passages (RAG) ...")
    query_vecs = await _embed([f"{label}. {desc}" for _, label, desc in items])  # v2: label in the query

    semaphore = asyncio.Semaphore(MAX_PARALLEL)
    done = 0

    async def process(i: int) -> Finding:
        nonlocal done
        key, label, desc = items[i]
        passages = _retrieve(query_vecs[i], chunks, vectors, query_text=f"{label} {desc}")
        async with semaphore:
            extraction = await _extract(label, desc, passages)
            classification = await _classify(label, extraction)
        reasons = validate_finding(key, extraction, classification, passages)
        norm_value, norm_unit = normalize(extraction)
        done += 1
        if on_progress:
            on_progress(f"Analyzed {done}/{len(items)}: {label}")
        return Finding(
            key=key, label=label, extraction=extraction, classification=classification,
            normalized_value=norm_value, normalized_unit=norm_unit,
            status="flag" if reasons else "ok",
            flag_reasons=reasons,
            passages=[{"page": p["page"], "text": p["text"]} for p in passages],
        )

    findings = list(await asyncio.gather(*(process(i) for i in range(len(items)))))

    _cross_check(findings)  # v2: deterministic accounting identities

    if on_progress:
        on_progress("Summarizing supported findings ...")
    summary = await _summarize(findings)

    report = Report(file_name=pdf_path.name, n_pages=n_pages, findings=findings, summary=summary)
    save_report(report)
    return report





def _result_path(file_name: str) -> Path:
    return RESULTS_DIR / f"{Path(file_name).stem}.json"


def save_report(report: Report) -> None:
    _result_path(report.file_name).write_text(report.model_dump_json(indent=2), encoding="utf-8")


def load_report(file_name: str) -> Report | None:
    path = _result_path(file_name)
    if path.exists():
        return Report.model_validate_json(path.read_text(encoding="utf-8"))
    return None





def export_csv(report: Report) -> bytes:
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow([
        "Parameter", "Category", "Value (analyst)", "Value (model)", "Normalized value",
        "Normalized unit", "Unit", "Currency", "Period", "Page", "Quote", "Status", "Review", "Flags",
    ])
    for f in report.findings:
        ex = f.extraction
        writer.writerow([
            f.label, f.classification.subcategory,
            f.corrected_value or ex.value_text or "", ex.value_text or "",
            f.normalized_value if f.normalized_value is not None else "", f.normalized_unit or "",
            ex.unit or "", ex.currency or "", ex.period or "",
            
            ex.page or "", ex.evidence_quote or "", f.status, f.review, " | ".join(f.flag_reasons),
        ])
    return buffer.getvalue().encode("utf-8-sig")