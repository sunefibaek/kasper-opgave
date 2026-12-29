# Process Diagrams (Mermaid)

## As-is process: manual extraction of key figures from an annual report

The analyst downloads the annual report PDF (often 100+ pages), scrolls and searches
manually, selects the relevant figures, loops back if something was missed, copies the
values into Excel, and finally checks that units and periods are consistent.

```mermaid
flowchart TD
    A["Download annual report PDF<br/>(100+ pages)"] --> B["Scroll and search the PDF manually<br/>for relevant figures"]
    B --> C["Select the relevant figures and metrics"]
    C --> D{"All relevant figures found?"}
    D -- "No" --> B
    D -- "Yes" --> E["Copy values into Excel"]
    E --> F["Check units, currency and periods manually"]
    F --> G["Final Excel report with the desired figures"]
```

## To-be process: LLM-supported report analyzer

The analyst uploads the PDF, selects parameters (or asks a free-text question), and the
system retrieves relevant passages with RAG, extracts and classifies values with LLMs,
validates them deterministically, and presents everything for human approval before export.

```mermaid
flowchart TD
    subgraph INPUT["1. Input"]
        A["Analyst uploads annual report PDF<br/>and selects parameters / asks a question"]
    end

    subgraph PREP["2. Preparation (code)"]
        B["Extract text page by page (pdfminer)"] --> C["Split into overlapping chunks"]
        C --> D["Embed chunks (text-embedding-3-small)"]
    end

    subgraph RAG["3. Retrieval (RAG)"]
        E["Embed each parameter definition"] --> F["Retrieve top-5 most relevant<br/>passages per parameter"]
    end

    subgraph LLM["4. LLM steps"]
        G["LLM call 1: Extraction<br/>(structured output: value, unit, currency,<br/>period, verbatim quote, page)"] --> H["LLM call 2: Classification<br/>(income statement, balance sheet, ...)"]
    end

    subgraph VAL["5. Deterministic validation (code)"]
        I["Check: quote verbatim in source? page match?<br/>currency/period present? ambiguous/conflicting?"] --> J{"Finding OK?"}
        J -- "No" --> K["Flag for analyst review"]
        J -- "Yes" --> L["Status: ok"]
    end

    subgraph HITL["6. Human in the loop"]
        M["Analyst reviews quote + page in the dashboard<br/>and approves or corrects each value"]
    end

    subgraph OUT["7. Output"]
        N["LLM call 3: Summary of approved findings only"]
        O["Export to JSON / CSV (Excel)"]
    end

    A --> B
    D --> E
    F --> G
    H --> I
    K --> M
    L --> M
    M --> N
    M --> O
```
