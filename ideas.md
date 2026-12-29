### Improvements
- Fine tune model to improve understanding of terminology and methodlogy of financial analysis. 
I.e. use previous anual reports with eksaples of how and what to extract in the app. 
- Use smaller fine-tuned model (i.e. https://huggingface.co/OVHaiLLM/Llama-Open-Finance-8B) to analyze based data based on plan from larger model. 
- Sentiment analysis (i.e. https://huggingface.co/ProsusAI/finbert) to determine the "status" of the company being analyzed. 
Based on the RAG analysis the company can be evaluated based on the financial indicators. 
- Add skills for each type of analysis.  

### Evaluation of the ideas above

- **Fine-tune a model on previous annual reports.** High potential value: annual reports share a very specific terminology and layout, so fine-tuning (or even just few-shot prompting with real excerpts) should improve extraction of exactly the fields the app needs. The catch is data: you need labeled extraction pairs, which you don't have yet. Cheaper first step: build the labeled set from the corrections analysts make in the review UI (see "feedback dataset" below), then use it for both evaluation and fine-tuning. Full fine-tuning is expensive; LoRA on a smaller finance model is the realistic path.
- **Smaller fine-tuned model (Llama-Open-Finance-8B) executing a plan from a larger model.** Good orchestrator/worker pattern: the large model plans and handles hard cases, the small finance-tuned model does the bulk extraction — better cost, latency, and data-residency story (relevant for the "would this work in the real world" section, since annual reports are confidential). Risk: small models are weaker at strict structured output and instruction following, so the pydantic schema and the deterministic validation layer become even more important. Must be benchmarked against the current single-model pipeline before adopting.
- **FinBERT sentiment for company "status".** Useful as an auxiliary signal, especially combined with the already-extracted outlook/guidance and risk fields. Caveats: FinBERT is trained on English financial news, not Danish/annual-report prose, so it should be validated on real reports before being trusted; and sentiment is not the same as financial health — keep it as a secondary indicator, never as a standalone verdict.
- **Skills per analysis type.** Conceptually right — ESG, financial ratios, and ownership/outlook analyses have different parameters, prompts, and validation rules. Implementation-wise this is just separate prompt+parameter bundles (the code already has parameter groups), possibly exposed as selectable "skills" in the UI. Start simple: financial vs. ESG bundles, and only add an agent/skill framework if a third type appears.

### Additional ideas

- **Table-aware extraction.** Most key figures live in tables, and pdfminer flattens them poorly. Add table extraction (pdfplumber/camelot) or render table pages to images and use a vision-capable model; this is likely the single biggest accuracy win.
- **Derived-metric cross-checks in code.** Compute e.g. EBIT margin = EBIT / revenue from extracted values and flag mismatches beyond tolerance. Catches extraction errors deterministically, no LLM needed.
- **Feedback dataset from the review UI.** Store every correction the analyst makes as (passages → corrected value) pairs. This gives you a real labeled dataset for evaluation, fine-tuning, and regression tests.
- **Real-world validation on actual annual reports.** Extend `validate_real.py` to a handful of real reports (e.g. Novo Nordisk, Vestas, Danske Bank) with hand-labeled values; report per-parameter F1 in the report's section 3. Synthetic data alone is not convincing.
- **OCR fallback for scanned PDFs.** Currently the app errors out on scanned reports; add an OCR step (e.g. pytesseract on rendered pages) — many older annual reports are scans.
- **Time benchmark.** Measure as-is vs. to-be time per report with a few test users; the guidance's section 4 asks what the app would change in the real world, and a measured time saving is the strongest argument.
- **Danish-language support.** Prompts are currently English-only; test on Danish annual reports and add Danish instructions/labels if the target users work in Danish.
- **Two-pass self-verification or model ensemble.** Run extraction twice (or with two models) and flag disagreements for review; cheap way to reduce silent hallucinations beyond the verbatim-quote check.
- **Direct .xlsx export with formatting** instead of CSV, and a comparison mode for two reports (year-over-year changes) — both are natural extensions of the existing export.
