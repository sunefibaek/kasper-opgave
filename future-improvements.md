# Future improvements (report section 5)

## Rækkefølge
- Lav SKILLS.md
- Sentiment analyse: er det godt eller skidt?
- Brug dedikeret finans model for bedre resultater. 
- Fine-tuning af eksisterende model

## Claude's uddybning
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
- **Sentiment analysis.** [FinBERT](https://huggingface.co/ProsusAI/finbert) on the management
  review and outlook, combined with the extracted guidance/risk fields, to signal whether
  the company's own narrative is positive or negative — an auxiliary indicator, never a
  standalone verdict.
- **Specialized / fine-tuned open-weights model.** A finance-tuned model (e.g.
  [Llama-Open-Finance-8B](https://huggingface.co/OVHaiLLM/Llama-Open-Finance-8B)) or a LoRA fine-tune on past annual reports and analyst
  corrections: cheaper, faster, and keeps confidential reports on-premise. Smaller models
  follow instructions less reliably, so the deterministic checks (grounding, cross-checks)
  and the human review step stay in place.

## Brief explanation of terms

- **Skill** — a packaged set of instructions (and support files) that an agent loads for a
  specific task, here one analysis domain with its own parameters, prompts and checks.
- **Fine-tuning** — training a pre-trained model further on domain data (here: annual
  reports with known correct extractions) so it learns the terminology and output format.
- **LoRA** — a parameter-efficient fine-tuning method that trains only a small low-rank
  adapter instead of the whole model; much cheaper, nearly as effective for style/domain.
- **Open-weights model** — a model whose trained weights are publicly downloadable and can
  run locally (e.g. via Ollama), unlike a closed API model.
- **On-premise** — running the model on your own hardware, so confidential documents never
  leave your environment.
- **Sentiment analysis** — classifying text tone (positive/negative/neutral); here with
  FinBERT, a BERT model pre-trained on financial text.
- **BERT** — a transformer language model that reads text bidirectionally; widely used for
  classification tasks like sentiment.
- **RAG (retrieval-augmented generation)** — first retrieving relevant passages from the
  document with embeddings, then letting the LLM answer only from those passages.
- **Embeddings** — vector representations of text where semantically similar passages are
  close together; used here for retrieval.
- **Human-in-the-loop** — a human reviews and approves the AI output before it is used;
  here the analyst approves or corrects every extracted value in the dashboard.
