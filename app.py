"""
KYC Risk Scorer - web version
-----------------------------
A Streamlit website for the same rules in kyc_risk_scorer.py.
It does NOT copy the rules: it imports them, so if you change a rule in
kyc_risk_scorer.py, the website changes too.

Run on your computer:   streamlit run app.py
"""

import csv
import io
from pathlib import Path

import altair as alt  # chart library that comes with Streamlit
import pandas as pd
import streamlit as st

# Re-use the functions and settings from the command-line version
from kyc_risk_scorer import HIGH_RISK_COUNTRIES, load_csv, risk_level, score_customer

HERE = Path(__file__).parent  # the folder this file is in

REQUIRED_COLUMNS = [
    "customer_id", "profile_name", "id_document_name", "nationality", "occupation",
    "is_pep", "account_age_days", "monthly_topup_sgd", "countries_last_30d", "failed_id_checks",
]
NUMBER_COLUMNS = ["account_age_days", "monthly_topup_sgd", "countries_last_30d", "failed_id_checks"]
MAX_ROWS = 5000  # keep uploads small so the free server stays fast

COUNTRIES = [
    "Singapore", "Malaysia", "Indonesia", "Philippines", "Vietnam", "India",
    "China", "Japan", "United Kingdom", "Germany",
] + HIGH_RISK_COUNTRIES

# Ready-made examples visitors can load with one click
EXAMPLES = {
    "Ordinary traveller": dict(
        profile_name="Tan Wei Ling", id_document_name="Tan Wei Ling", nationality="Singapore",
        occupation="Teacher", is_pep=False, account_age_days=420, monthly_topup_sgd=800.0,
        countries_last_30d=2, failed_id_checks=0),
    "Sanctions match (spelling variation)": dict(
        profile_name="Victor Drazen", id_document_name="Victor Drazen", nationality="Novaria",
        occupation="Business Owner", is_pep=False, account_age_days=12, monthly_topup_sgd=18000.0,
        countries_last_30d=6, failed_id_checks=1),
    "Politically exposed person (PEP)": dict(
        profile_name="Daniel Koh", id_document_name="Daniel Koh", nationality="Singapore",
        occupation="Government Minister", is_pep=True, account_age_days=500, monthly_topup_sgd=3000.0,
        countries_last_30d=4, failed_id_checks=0),
    "Name doesn't match ID": dict(
        profile_name="James Wong", id_document_name="Jonathan Lee", nationality="Singapore",
        occupation="Freelancer", is_pep=False, account_age_days=5, monthly_topup_sgd=7000.0,
        countries_last_30d=1, failed_id_checks=3),
}

LEVEL_ORDER = ["High", "Medium", "Low"]
LEVEL_COLOURS = ["#d64545", "#e8a33d", "#3a9d5d"]  # red, orange, green


@st.cache_data
def get_sanctions_list():
    return load_csv(HERE / "sanctions_list.csv")


def show_level(level, action):
    """Show the risk level in red, orange or green."""
    message = f"**{level} risk** - recommended action: {action}"
    if level == "High":
        st.error(message, icon=":material/gpp_bad:")
    elif level == "Medium":
        st.warning(message, icon=":material/policy:")
    else:
        st.success(message, icon=":material/verified_user:")


def read_uploaded_csv(uploaded_file):
    """Turn an uploaded CSV into a list of dictionaries, or return an error message."""
    try:
        text = uploaded_file.getvalue().decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "The file isn't a readable CSV (it should be saved as UTF-8)."
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return None, "The file has no customer rows."
    missing = [c for c in REQUIRED_COLUMNS if c not in rows[0]]
    if missing:
        return None, "Missing columns: " + ", ".join(missing)
    if len(rows) > MAX_ROWS:
        return None, f"Please upload {MAX_ROWS:,} rows or fewer."
    return rows, None


def screen_batch(customers, sanctions_list):
    """Score every customer. Rows with broken numbers are skipped and reported."""
    results, skipped = [], []
    for i, customer in enumerate(customers, start=2):  # row 1 is the header
        try:
            for col in NUMBER_COLUMNS:
                float(customer[col])
            score, reasons = score_customer(customer, sanctions_list)
        except (ValueError, TypeError):
            skipped.append(i)
            continue
        level, action = risk_level(score)
        results.append({
            "Customer ID": customer["customer_id"],
            "Name": customer["profile_name"],
            "Score": score,
            "Level": level,
            "Action": action,
            "Reasons": "; ".join(reasons) if reasons else "No red flags found",
        })
    results.sort(key=lambda r: r["Score"], reverse=True)
    return results, skipped


# ---------------------------------------------------------------------------
# PAGE LAYOUT
# ---------------------------------------------------------------------------

st.set_page_config(page_title="KYC Risk Scorer", page_icon=":material/shield_person:", layout="wide")

st.title("KYC Risk Scorer")
st.write(
    "Screens customer profiles the way a KYC analyst at a payments company would: "
    "sanctions screening, PEP checks, ID mismatches and unusual spending. "
    "Every customer gets a risk score, a risk level and the reasons behind it."
)
st.info(
    "Demo only. It uses made-up customers, a made-up sanctions list and fictional "
    "high-risk countries (Ruritania, Novaria). Please don't enter real people's details. "
    "Nothing you type is saved.",
    icon=":material/info:",
)

sanctions_list = get_sanctions_list()
tab_single, tab_batch, tab_rules = st.tabs(["Check one customer", "Screen a batch", "How it works"])

# ---- Tab 1: one customer ----------------------------------------------------
with tab_single:
    example_name = st.selectbox("Start from an example", list(EXAMPLES.keys()))
    ex = EXAMPLES[example_name]
    k = example_name  # adding this to each key resets the form when the example changes

    with st.form("single_customer"):
        col1, col2 = st.columns(2)
        with col1:
            profile_name = st.text_input("Name on profile", ex["profile_name"], key=f"pn{k}")
            id_name = st.text_input("Name on ID document", ex["id_document_name"], key=f"idn{k}")
            nationality = st.selectbox(
                "Nationality", COUNTRIES, index=COUNTRIES.index(ex["nationality"]), key=f"nat{k}",
                format_func=lambda c: f"{c} (high-risk example)" if c in HIGH_RISK_COUNTRIES else c,
            )
            occupation = st.text_input("Occupation", ex["occupation"], key=f"occ{k}")
            is_pep = st.checkbox("Politically exposed person (PEP)", ex["is_pep"], key=f"pep{k}")
        with col2:
            account_age = st.number_input("Account age (days)", 0, 10000, ex["account_age_days"], 1, key=f"age{k}")
            topup = st.number_input("Monthly top-up (S$)", 0.0, 1_000_000.0, ex["monthly_topup_sgd"], 100.0, key=f"top{k}")
            countries = st.number_input("Countries spent in (last 30 days)", 0, 200, ex["countries_last_30d"], 1, key=f"cty{k}")
            failed = st.number_input("Failed ID checks", 0, 50, ex["failed_id_checks"], 1, key=f"fail{k}")
        submitted = st.form_submit_button("Check risk", type="primary")

    if submitted:
        if not profile_name.strip() or not id_name.strip():
            st.error("Enter both the profile name and the ID name first.")
        else:
            customer = {
                "profile_name": profile_name, "id_document_name": id_name,
                "nationality": nationality, "occupation": occupation,
                "is_pep": "Y" if is_pep else "N", "account_age_days": str(int(account_age)),
                "monthly_topup_sgd": str(topup), "countries_last_30d": str(int(countries)),
                "failed_id_checks": str(int(failed)),
            }
            score, reasons = score_customer(customer, sanctions_list)
            level, action = risk_level(score)

            st.metric("Risk score", score)
            show_level(level, action)
            st.subheader("Why")
            if reasons:
                for reason in reasons:
                    st.markdown(f"- {reason}")
            else:
                st.markdown("- No red flags found")

# ---- Tab 2: many customers ---------------------------------------------------
with tab_batch:
    st.write(
        "Screens the 25 sample customers, or upload your own CSV with the same columns "
        "(download the sample below to see the format)."
    )
    uploaded = st.file_uploader("Upload a customer CSV (optional)", type="csv")

    if uploaded is not None:
        customers, error = read_uploaded_csv(uploaded)
        if error:
            st.error(error)
            customers = None
    else:
        customers = load_csv(HERE / "customers.csv")

    if customers:
        results, skipped = screen_batch(customers, sanctions_list)
        if skipped:
            st.warning("Skipped rows with invalid numbers: " + ", ".join(map(str, skipped)))

        if results:
            df = pd.DataFrame(results)
            counts = df["Level"].value_counts().reindex(LEVEL_ORDER, fill_value=0)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Screened", len(df))
            c2.metric("High risk", int(counts["High"]))
            c3.metric("Medium risk", int(counts["Medium"]))
            c4.metric("Low risk", int(counts["Low"]))

            # Bar chart: High -> Medium -> Low, coloured red / orange / green
            chart_data = pd.DataFrame({"Level": LEVEL_ORDER, "Customers": counts.values})
            chart = alt.Chart(chart_data).mark_bar(size=22, cornerRadiusEnd=4).encode(
                x=alt.X("Customers:Q", title="Number of customers",
                        axis=alt.Axis(format="d", tickMinStep=1)),
                y=alt.Y("Level:N", sort=LEVEL_ORDER, title=None),
                color=alt.Color("Level:N", scale=alt.Scale(domain=LEVEL_ORDER, range=LEVEL_COLOURS), legend=None),
                tooltip=["Level", "Customers"],
            ).properties(height=150)
            st.altair_chart(chart, width="stretch")

            st.dataframe(df, hide_index=True, width="stretch")
            st.download_button(
                "Download results (CSV)", df.to_csv(index=False), "risk_results.csv", "text/csv",
            )

    with open(HERE / "customers.csv", encoding="utf-8") as f:
        st.download_button("Download sample customers.csv", f.read(), "customers.csv", "text/csv")

# ---- Tab 3: the rulebook ----------------------------------------------------
with tab_rules:
    st.markdown(
        """
| Check | Points | Why it matters |
|---|---|---|
| Name is 85%+ similar to a sanctions list name | +100 | Firms must not serve sanctioned people |
| Customer is a PEP | +40 | Higher corruption risk, so enhanced checks are needed |
| Profile name doesn't match ID name | +30 | Possible identity fraud |
| High-risk nationality | +30 | Weak anti-money-laundering controls |
| Monthly top-up over S$10,000 | +20 | Unusually large for a travel wallet |
| Account under 30 days with top-up over S$5,000 | +15 | "Load and go" money-mule pattern |
| Spending in more than 5 countries in 30 days | +15 | Possible card sharing or account takeover |
| 2+ failed ID checks | +20 | Possible fake documents |
| Student spending over S$3,000 a month | +15 | Spending doesn't fit the profile |

**Score bands:** 0–29 Low (approve) · 30–59 Medium (manual review) · 60+ High (enhanced due diligence / escalate)

**Name matching** uses Python's `difflib`, so spelling variations still match,
for example "Victor Drazen" vs "Viktor Drazen".
        """
    )
    with st.expander("See the made-up sanctions list"):
        st.dataframe(pd.DataFrame(sanctions_list), hide_index=True)
    st.caption(
        "Limitations: real screening uses official sanctions lists and adverse-media checks, "
        "and point values are set by a compliance team under MAS rules. "
        "A human analyst still reviews every match."
    )
