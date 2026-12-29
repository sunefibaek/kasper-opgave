---
name: balance-sheet-analysis
description: Load this skill when analyzing a company's balance sheet from an annual report — assets, liabilities, equity, solvency, liquidity, working capital and risk flags. Use it to choose parameters, compute ratios, set flags and structure the analyst-facing summary.
---

# Balance Sheet Analysis

Use this skill when the task is to analyze the balance sheet of a company based on
its annual report, typically together with the Report Analyzer app in this project.

## 1. Choose the parameters to extract

Always include the balance group from the app:

- `total_assets`, `equity`, `total_liabilities`, `cash`, `net_debt`, `inventories`

Add these when available (they feed the ratios and risk flags):

- From the income group: `revenue`, `operating_profit`, `ebitda`, `net_profit`
- From the cash flow group: `cf_operating`, `capex`, `free_cash_flow`
- From the ratios group: `equity_ratio`, `roe` (to cross-check computed values)

If the user asks about development over time, also extract the prior-year figures by
asking a custom question: "What were total assets, equity and net debt in the
previous reporting year?"

## 2. Compute the ratios in code (do not trust the model with arithmetic)

Use `ratios.md` in this directory for formulas, units and thresholds. Compute:

- equity ratio = equity / total assets
- gearing = net debt / equity
- net debt / EBITDA
- current ratio and quick ratio (needs current assets / current liabilities —
  ask a custom question if not extracted)
- working capital = current assets − current liabilities
- ROE = net profit / equity and ROIC = operating profit after tax / (equity + net debt)
- inventories and receivables as % of revenue

Normalize units first (the app stores normalized values); all ratio inputs must be in
the same currency and unit.

## 3. Set risk flags

Flag for analyst review when:

- equity ratio below ~30% (or negative equity — always flag)
- net debt / EBITDA above ~3x, or net debt rising while EBITDA falls
- current ratio below 1, or quick ratio below 0.7
- inventories or receivables growing faster than revenue
- large goodwill/intangibles relative to equity (ask a custom question:
  "What is the carrying amount of goodwill and intangible assets?")
- operating cash flow does not cover capex + net debt change

## 4. Structure the summary

Write the balance sheet summary in this order, citing the page for every number
(the app already enforces this):

1. Size and development (total assets, equity, net debt vs. prior year)
2. Structure (asset composition, funding mix)
3. Solvency (equity ratio, gearing, net debt/EBITDA)
4. Liquidity (current/quick ratio, cash, working capital)
5. Returns (ROE, ROIC)
6. Risk flags from step 3, each with its source page

## 5. Validation rules

- Every figure must have a verbatim quote and page number; anything flagged or
  ambiguous goes to human review, never into the summary as fact.
- Cross-check the app's extracted `equity_ratio` / `roe` against the values computed
  in step 2; if they differ beyond rounding, flag the discrepancy.
- State currency, unit and period with every number.
