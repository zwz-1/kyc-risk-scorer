"""
KYC Risk Scorer
---------------
A simple rule-based tool that checks customer profiles the way a KYC analyst
would, gives each customer a risk score, and explains WHY.

All customer data and sanctions names in this project are made up.
The "high-risk countries" are fictional examples. A real system would use
official lists (e.g. FATF's list of high-risk jurisdictions, UN/MAS sanctions lists).

How to run:   python kyc_risk_scorer.py
Output:       prints a summary, and saves results to risk_results.csv
"""

import csv
from difflib import SequenceMatcher  # built into Python, used to compare names

# ---------------------------------------------------------------------------
# 1. SETTINGS - the "rulebook". Change these numbers to tune the scorer.
# ---------------------------------------------------------------------------

HIGH_RISK_COUNTRIES = ["Ruritania", "Novaria"]  # fictional examples

NAME_MATCH_THRESHOLD = 0.85   # 1.0 = identical names, 0.0 = completely different
LARGE_TOPUP_SGD = 10000       # monthly top-up we treat as "very large"
NEW_ACCOUNT_DAYS = 30         # accounts younger than this are "new"
NEW_ACCOUNT_TOPUP_SGD = 5000  # big money on a new account is a red flag
MANY_COUNTRIES = 5            # spending in more countries than this in 30 days
FAILED_ID_LIMIT = 2           # this many failed ID checks or more is a red flag

# Score bands -> what the analyst should do next
LOW_MAX = 29      # 0-29   Low     -> approve
MEDIUM_MAX = 59   # 30-59  Medium  -> manual review
                  # 60+    High    -> enhanced due diligence (EDD) / escalate


# ---------------------------------------------------------------------------
# 2. HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def name_similarity(name_a, name_b):
    """Return how similar two names are, from 0.0 to 1.0.
    Lowercasing first means 'TAN WEI LING' and 'Tan Wei Ling' count as the same."""
    return SequenceMatcher(None, name_a.lower().strip(), name_b.lower().strip()).ratio()


def load_csv(filename):
    """Read a CSV file and return a list of rows (each row is a dictionary)."""
    with open(filename, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_sanctions(customer, sanctions_list):
    """Compare both of the customer's names against every sanctioned name.
    Return the closest match and its similarity score."""
    best_match, best_score = None, 0.0
    for entry in sanctions_list:
        for name in (customer["profile_name"], customer["id_document_name"]):
            score = name_similarity(name, entry["listed_name"])
            if score > best_score:
                best_match, best_score = entry["listed_name"], score
    return best_match, best_score


# ---------------------------------------------------------------------------
# 3. THE RULES - each rule adds points and records a reason
# ---------------------------------------------------------------------------

def score_customer(customer, sanctions_list):
    score = 0
    reasons = []

    # Turn text from the CSV into numbers we can compare
    account_age = int(customer["account_age_days"])
    topup = float(customer["monthly_topup_sgd"])
    countries = int(customer["countries_last_30d"])
    failed_checks = int(customer["failed_id_checks"])

    # Rule 1: Sanctions screening (the most serious check)
    match, similarity = check_sanctions(customer, sanctions_list)
    if similarity >= NAME_MATCH_THRESHOLD:
        score += 100
        reasons.append(f"Possible sanctions match: '{match}' ({similarity:.0%} similar)")

    # Rule 2: Politically Exposed Person (PEP)
    if customer["is_pep"].upper() == "Y":
        score += 40
        reasons.append("Customer is a PEP - needs enhanced checks")

    # Rule 3: Name on profile does not match name on ID document
    id_similarity = name_similarity(customer["profile_name"], customer["id_document_name"])
    if id_similarity < NAME_MATCH_THRESHOLD:
        score += 30
        reasons.append(f"Profile name and ID name differ ({id_similarity:.0%} similar)")

    # Rule 4: Nationality is on the high-risk country list
    if customer["nationality"] in HIGH_RISK_COUNTRIES:
        score += 30
        reasons.append(f"High-risk nationality: {customer['nationality']}")

    # Rule 5: Very large monthly top-ups
    if topup > LARGE_TOPUP_SGD:
        score += 20
        reasons.append(f"Very large monthly top-up: S${topup:,.0f}")

    # Rule 6: Brand-new account moving a lot of money
    if account_age < NEW_ACCOUNT_DAYS and topup > NEW_ACCOUNT_TOPUP_SGD:
        score += 15
        reasons.append(f"New account ({account_age} days) with high top-up")

    # Rule 7: Spending in many countries in a short time
    if countries > MANY_COUNTRIES:
        score += 15
        reasons.append(f"Spent in {countries} countries in the last 30 days")

    # Rule 8: Repeated failed identity checks
    if failed_checks >= FAILED_ID_LIMIT:
        score += 20
        reasons.append(f"{failed_checks} failed ID verification attempts")

    # Rule 9: Student with income-level spending (doesn't fit the profile)
    if customer["occupation"].lower() == "student" and topup > 3000:
        score += 15
        reasons.append("Spending is high for a student profile")

    return score, reasons


def risk_level(score):
    """Turn a number into a level and a recommended action."""
    if score <= LOW_MAX:
        return "Low", "Approve"
    elif score <= MEDIUM_MAX:
        return "Medium", "Manual review"
    else:
        return "High", "Enhanced due diligence / escalate to Compliance"


# ---------------------------------------------------------------------------
# 4. MAIN PROGRAM
# ---------------------------------------------------------------------------

def main():
    customers = load_csv("customers.csv")
    sanctions_list = load_csv("sanctions_list.csv")

    results = []
    for customer in customers:
        score, reasons = score_customer(customer, sanctions_list)
        level, action = risk_level(score)
        results.append({
            "customer_id": customer["customer_id"],
            "profile_name": customer["profile_name"],
            "risk_score": score,
            "risk_level": level,
            "recommended_action": action,
            "reasons": "; ".join(reasons) if reasons else "No red flags found",
        })

    # Highest risk first, so the analyst sees the most urgent cases on top
    results.sort(key=lambda r: r["risk_score"], reverse=True)

    # Save the full report
    with open("risk_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # Print a short summary
    counts = {"Low": 0, "Medium": 0, "High": 0}
    for r in results:
        counts[r["risk_level"]] += 1

    print(f"Screened {len(results)} customers")
    print(f"  High: {counts['High']}   Medium: {counts['Medium']}   Low: {counts['Low']}\n")
    print("Cases needing attention:")
    for r in results:
        if r["risk_level"] != "Low":
            print(f"  [{r['risk_level']:<6}] {r['customer_id']} {r['profile_name']:<15} score {r['risk_score']:>3}")
            print(f"           -> {r['reasons']}")
    print("\nFull report saved to risk_results.csv")


if __name__ == "__main__":
    main()
