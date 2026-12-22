# KYC Risk Scorer

A rule-based Python tool that screens customer profiles the way a KYC (Know Your Customer) analyst at a payments company would. It gives every customer a risk score, puts them into Low, Medium or High risk, recommends what to do next, and records the reasons behind each decision.

All customer data and sanctions names here are made up. The "high-risk countries" (Ruritania, Novaria) are fictional placeholders.

## What it checks

| # | Check | Points | Why it matters in KYC |
|---|-------|--------|-----------------------|
| 1 | Name is similar to a name on the sanctions list (85%+ match) | +100 | Banks and payment firms must not serve sanctioned people |
| 2 | Customer is a Politically Exposed Person (PEP) | +40 | Higher bribery and corruption risk, so enhanced checks are needed |
| 3 | Profile name doesn't match ID document name | +30 | Possible identity fraud or a fake account |
| 4 | Nationality is on the high-risk country list | +30 | Weak anti-money-laundering controls in that country |
| 5 | Monthly top-up over S$10,000 | +20 | Unusually large amounts for a travel wallet |
| 6 | Account under 30 days old with top-up over S$5,000 | +15 | "Load and go" pattern seen in money mule accounts |
| 7 | Spending in more than 5 countries in 30 days | +15 | Possible card sharing or account takeover |
| 8 | 2 or more failed ID verification attempts | +20 | Someone may be trying to pass with fake documents |
| 9 | Student spending over S$3,000 a month | +15 | Spending doesn't fit the customer's profile |

| Score | Level | Action |
|-------|-------|--------|
| 0–29 | Low | Approve |
| 30–59 | Medium | Manual review by an analyst |
| 60+ | High | Enhanced due diligence / escalate to Compliance |

## How names are compared

It uses Python's built-in `difflib.SequenceMatcher`, which gives a similarity score from 0 to 1. This catches spelling variations: "Victor Drazen" still matches "Viktor Drazen" on the sanctions list, because real screening has to handle typos and different spellings of the same name.

## Try it online

**Live demo:** https://kyc-risk-scorer-wz.streamlit.app/

On the website you can:
- **Check one customer:** pick an example or type your own details and see the score and reasons straight away.
- **Screen a batch:** screen all 25 sample customers, or upload your own CSV in the same format, and download the results.
- **How it works:** see the full rulebook and the made-up sanctions list.

## How to run on your computer

Command-line version (no extra libraries needed):

```
python kyc_risk_scorer.py
```

It reads `customers.csv` and `sanctions_list.csv`, prints a summary, and saves `risk_results.csv` with the highest-risk customers first.

Website version:

```
pip install -r requirements.txt
streamlit run app.py
```

## Files

| File | What it does |
|------|--------------|
| `kyc_risk_scorer.py` | The rules and scoring logic, plus the command-line version |
| `app.py` | The website (Streamlit). It imports the rules from `kyc_risk_scorer.py`, so both versions always match |
| `customers.csv` | 25 made-up customer profiles |
| `sanctions_list.csv` | Made-up sanctions list |
| `requirements.txt` | Libraries the website needs |

## Limitations (things I'd improve)

- Real screening uses official lists (UN, MAS and other sanctions lists) and adverse media checks, not a sample file.
- The point values are my own estimates. A real compliance team would set them based on its risk appetite and the regulations (in Singapore, MAS Notice PSN01 for payment service providers).
- Fuzzy matching can give false positives (different people with similar names), so a human analyst still reviews every match.
- Next steps: add date of birth to sanctions matching to cut false positives, and add charts of results.
