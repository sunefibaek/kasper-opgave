# Balance sheet ratio reference

All inputs must be normalized to the same currency and unit (the app provides
`normalized_value` / `normalized_unit` for this). Percentages are returned as numbers
in percent (e.g. 42.5 means 42.5%).

## Solvency

| Ratio | Formula | Healthy range (rule of thumb) |
|---|---|---|
| Equity ratio | equity / total assets × 100 | > 30% (30–50% typical for solid industrials) |
| Gearing | net debt / equity × 100 | < 100% |
| Net debt / EBITDA | net debt / EBITDA | < 3x |

## Liquidity

| Ratio | Formula | Healthy range |
|---|---|---|
| Current ratio | current assets / current liabilities | > 1.5 |
| Quick ratio | (current assets − inventories) / current liabilities | > 1.0 |
| Working capital | current assets − current liabilities | positive |

## Returns

| Ratio | Formula |
|---|---|
| ROE | net profit / average equity × 100 (use latest equity if prior year unavailable) |
| ROIC | operating profit × (1 − tax rate) / (equity + net debt) × 100 — if no tax rate is extracted, use operating profit / (equity + net debt) and state the simplification |

## Efficiency / working capital

| Metric | Formula | Note |
|---|---|---|
| Inventories / revenue | inventories / revenue × 100 | compare with prior year and peers |
| Receivables / revenue | receivables / revenue × 100 | rising share can signal channel stuffing or weaker customers |

## Risk flag thresholds

- Negative equity, or equity ratio < 30% → flag solvency
- Net debt / EBITDA > 3 → flag leverage
- Current ratio < 1 or quick ratio < 0.7 → flag liquidity
- Inventories/revenue or receivables/revenue rising year-over-year while revenue falls → flag
- Goodwill + intangibles > 50% of equity → flag (ask custom question for the amounts)
- cf_operating < capex + increase in net debt → flag (cash flow does not fund investments and debt)
