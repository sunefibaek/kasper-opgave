"""generate.py - synthetic report pages with known answers."""
import json, random
from pathlib import Path
from openai import OpenAI
import core_functionality as core
client = OpenAI(base_url=core.OLLAMA_URL, api_key="ollama", timeout=600)
random.seed(42)
OUT = Path(__file__).parent / "generated-data.jsonl"

ITEMS = {  # key: (expected subcategory, unit)
    "revenue": ("income_statement", "million"), "operating_profit": ("income_statement", "million"),
    "net_profit": ("income_statement", "million"), "total_assets": ("balance_sheet", "million"),
    "equity": ("balance_sheet", "million"), "cf_operating": ("cash_flow", "million"),
    "equity_ratio": ("ratio", "%"), "dividend": ("shareholder_return", "million"),
}
STYLES = ["management review prose", "a financial highlights table as plain text",
          "a note to the financial statements", "a CEO letter"]

def number(unit):
    return round(random.uniform(15, 70), 1) if unit == "%" else random.randint(120, 9800)

with OUT.open("w", encoding="utf-8") as f:
    for key, (category, unit) in ITEMS.items():
        for i, case in enumerate(["present", "present", "present", "absent", "conflicting"]):
            value, other = number(unit), number(unit)
            currency = random.choice(["DKK", "EUR", "USD"])
            money = "%" if unit == "%" else f"{currency} million"
            name = key.replace("_", " ").replace("cf operating", "cash flow from operating activities")
            rule = {
                "present": f"State that {name} for 2025 was {value:,} {money}. Also give the 2024 figure of {other:,} {money}.",
                "absent": f"Do NOT mention {name} or any figure it could be derived from.",
                "conflicting": f"State {name} for 2025 as {value:,} {money} in one place and as {other:,} {money} in another, without explanation.",
            }[case]
            prompt = (f"Write one page (150-250 words) from the 2025 annual report of a fictional company, "
                      f"in English, as {random.choice(STYLES)}. Include a few other unrelated figures. {rule}")
            text = client.chat.completions.create(
                model=core.MODEL, messages=[{"role": "user", "content": prompt}]).choices[0].message.content
            if case != "absent" and f"{value:,}" not in text:
                print("skipped (value missing):", key, case)
                continue
            f.write(json.dumps({"id": f"{key}-{i}", "key": key, "case": case, "value": value,
                                "category": category, "text": text}) + "\n")
            print(key, case)