# Future improvements (report section 5)

The natural next step is to turn the app from a single-purpose extractor into a small
suite of analysis skills — balance-sheet analysis, income-statement analysis, cash-flow
analysis, ESG — each with its own parameters, prompts and validation rules (a
balance-sheet-analysis skill is already drafted in this repo). On top of the extracted
figures, a sentiment layer (e.g. FinBERT applied to the management review and outlook
sections) could indicate whether the narrative tone is positive or negative, complementing
the hard financial indicators. Finally, the pipeline could move from a closed API model to
a specialized open-weights finance model — or a fine-tuned version of one — which would cut
cost and latency and keep confidential annual reports on-premise; the deterministic
validation layer and human-in-the-loop review would remain the safety net, since smaller
models follow instructions less reliably. In the ideal end state, an analyst uploads an
annual report, picks an analysis skill, and receives a validated, source-cited briefing
with a sentiment signal in minutes instead of hours.

- **Analysis skills per domain.** Balance sheet, income statement, cash flow, ESG — each
  with its own parameter set, prompts and validation rules (see
  `.agents/skills/balance-sheet-analysis/`). Skills also generate the labeled data that
  the later steps need.
- **Sentiment analysis.** FinBERT (or a Danish-capable alternative) on the management
  review and outlook, combined with the extracted guidance/risk fields, to signal whether
  the company's own narrative is positive or negative — an auxiliary indicator, never a
  standalone verdict.
- **Specialized / fine-tuned open-weights model.** A finance-tuned model (e.g.
  Llama-Open-Finance-8B) or a LoRA fine-tune on past annual reports and analyst
  corrections: cheaper, faster, and keeps confidential reports on-premise. Smaller models
  follow instructions less reliably, so the deterministic checks (grounding, cross-checks)
  and the human review step stay in place.
