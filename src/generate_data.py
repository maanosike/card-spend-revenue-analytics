"""
Generate a realistic synthetic dataset for a fictional European corporate-card
fintech ("Ledgerline") serving SMB customers, Jan 2025 - Dec 2026.

Revenue streams modelled (how real spend-management fintechs earn money):
  1. Subscription fees  - monthly plan fee (Starter / Pro / Enterprise)
  2. Interchange        - a % of every approved card transaction, paid by the merchant's bank
  3. FX fees            - a % markup on transactions in a non-EUR currency (lower on higher plans)

Built-in behaviour the analysis should uncover:
  - churn is driven by low card adoption and declining spend (a hidden "engagement" score)
  - Starter customers with heavy foreign-currency spend overpay on FX and churn more
Real card data is confidential; every assumption is documented here.

Run:  python src/generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)
MONTHS = pd.period_range("2025-01", "2026-12", freq="M")

# ---------------------------------------------------------------- reference tables
plans = pd.DataFrame([
    ("Starter",    49.0, 0.020, 0.00),
    ("Pro",       199.0, 0.010, -0.55),
    ("Enterprise", 699.0, 0.005, -0.95),
], columns=["plan", "monthly_fee_eur", "fx_fee_rate", "_churn_effect"])

categories = pd.DataFrame([
    # category, interchange rate (EEA commercial card), share of spend count, mean ticket EUR, share non-EUR
    ("Software & SaaS",     0.0140, 0.20,  95, 0.55),
    ("Cloud & Hosting",     0.0120, 0.07, 420, 0.60),
    ("Advertising",         0.0130, 0.10, 650, 0.50),
    ("Travel - Flights",    0.0160, 0.07, 380, 0.25),
    ("Travel - Hotels",     0.0160, 0.07, 290, 0.30),
    ("Meals & Entertainment", 0.0150, 0.22,  48, 0.10),
    ("Office & Supplies",   0.0130, 0.12, 120, 0.05),
    ("Fuel & Transport",    0.0090, 0.15,  70, 0.05),
], columns=["merchant_category", "interchange_rate", "_freq", "_ticket", "_non_eur"])
categories.insert(0, "category_id", range(1, len(categories) + 1))

INDUSTRIES = {  # industry: (spend multiplier, category tilt toward software/ads)
    "Tech & SaaS": (1.25, 1.6), "Marketing Agency": (1.15, 1.8), "E-commerce": (1.10, 1.5),
    "Professional Services": (0.95, 0.8), "Construction": (0.90, 0.4), "Hospitality": (0.85, 0.5),
}
COUNTRIES = {"DE": .34, "FR": .14, "NL": .11, "ES": .10, "IT": .10, "AT": .09, "BE": .07, "IE": .05}
SIZES = {"1-10": (.30, 6), "11-50": (.38, 25), "51-200": (.22, 90), "201-500": (.10, 280)}
CHANNELS = {"Organic search": .30, "Paid ads": .25, "Partner (accountant)": .25, "Outbound sales": .20}

# ---------------------------------------------------------------- companies
N = 620
size_band = rng.choice(list(SIZES), N, p=[v[0] for v in SIZES.values()])
employees = np.array([max(2, int(rng.normal(SIZES[s][1], SIZES[s][1] * .3))) for s in size_band])
plan_p = {"1-10": [.80, .18, .02], "11-50": [.55, .38, .07], "51-200": [.25, .55, .20], "201-500": [.05, .45, .50]}
plan = np.array([rng.choice(plans.plan, p=plan_p[s]) for s in size_band])
signup = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 1000, N), unit="D")
companies = pd.DataFrame({
    "company_id": np.arange(1001, 1001 + N),
    "company_name": [f"Client {i:04d}" for i in range(1, N + 1)],
    "industry": rng.choice(list(INDUSTRIES), N),
    "country": rng.choice(list(COUNTRIES), N, p=list(COUNTRIES.values())),
    "size_band": size_band, "employees": employees, "plan": plan,
    "acquisition_channel": rng.choice(list(CHANNELS), N, p=list(CHANNELS.values())),
    "signup_date": signup.normalize(),
})
companies = companies[companies.signup_date <= "2026-10-31"].reset_index(drop=True)

# cards issued vs. actually used (adoption drives retention)
companies["cards_issued"] = np.maximum(2, (companies.employees * rng.uniform(.15, .45, len(companies))).astype(int))
adoption = np.clip(rng.beta(4, 3, len(companies)), .15, .98)
companies["_adoption"] = adoption
companies["_fx_heavy"] = rng.random(len(companies)) < np.where(companies.industry.isin(["Tech & SaaS", "Marketing Agency", "E-commerce"]), .45, .15)

# ---------------------------------------------------------------- monthly lifecycle simulation
plan_effect = plans.set_index("plan")._churn_effect
churn_month, monthly = {}, []
for _, c in companies.iterrows():
    first = max(pd.Period(c.signup_date, "M"), MONTHS[0])
    e = rng.normal(0, 1)                         # hidden engagement
    drift = rng.choice([0.02, -0.22], p=[.75, .25])  # some customers fade away
    for m in MONTHS:
        if m < first:
            continue
        e += drift + rng.normal(0, .25)
        logit = (-4.6 - 1.3 * e + plan_effect[c.plan] - 2.6 * (c._adoption - .55)
                 + (.55 if (c.plan == "Starter" and c._fx_heavy) else 0))
        tenure = (m - pd.Period(c.signup_date, "M")).n
        if tenure >= 2 and rng.random() < 1 / (1 + np.exp(-logit)):
            churn_month[c.company_id] = m
            break
        monthly.append((c.company_id, m, e))
companies["churn_date"] = companies.company_id.map(lambda i: churn_month[i].to_timestamp(how="end").normalize() if i in churn_month else pd.NaT)
companies["status"] = np.where(companies.churn_date.notna(), "Churned", "Active")

# ---------------------------------------------------------------- cards
card_rows = []
for _, c in companies.iterrows():
    for k in range(c.cards_issued):
        active = rng.random() < c._adoption
        card_rows.append((c.company_id, rng.choice(["Virtual", "Physical"], p=[.55, .45]), active))
cards = pd.DataFrame(card_rows, columns=["company_id", "card_type", "_active"])
cards.insert(0, "card_id", np.arange(500001, 500001 + len(cards)))
cards["issued_date"] = cards.company_id.map(companies.set_index("company_id").signup_date) + pd.to_timedelta(rng.integers(0, 40, len(cards)), unit="D")

# ---------------------------------------------------------------- transactions
cfreq = categories._freq.values / categories._freq.sum()
comp_idx = companies.set_index("company_id")
active_cards = cards[cards._active].groupby("company_id").card_id.apply(np.array).to_dict()
tx = []
for cid, m, e in monthly:
    c = comp_idx.loc[cid]
    cids = active_cards.get(cid)
    if cids is None or len(cids) == 0:
        continue
    spend_mult = INDUSTRIES[c.industry][0] * np.exp(.45 * e)
    # disengaging customers leave cards unused: share of cards used this month depends on engagement
    used = rng.random(len(cids)) < 1 / (1 + np.exp(-(1.2 + 1.1 * e)))
    cids = cids[used]
    if len(cids) == 0:
        continue
    n = rng.poisson(len(cids) * 3.0 * spend_mult)
    if n == 0:
        continue
    tilt = INDUSTRIES[c.industry][1]
    p = cfreq.copy(); p[[0, 1, 2]] *= tilt; p /= p.sum()
    cat = rng.choice(len(categories), n, p=p)
    ticket = categories._ticket.values[cat] * rng.lognormal(0, .7, n)
    non_eur_p = categories._non_eur.values[cat] * (1.6 if c._fx_heavy else .6)
    days = rng.integers(0, m.days_in_month, n)
    status = np.where(rng.random(n) < .035, "Declined", "Approved")
    tx.append(pd.DataFrame({
        "company_id": cid, "card_id": rng.choice(cids, n), "category_id": cat + 1,
        "txn_date": m.to_timestamp() + pd.to_timedelta(days, unit="D"),
        "amount_eur": np.round(ticket, 2),
        "is_foreign_currency": rng.random(n) < np.clip(non_eur_p, 0, .95),
        "status": status,
    }))
tx = pd.concat(tx, ignore_index=True).sort_values("txn_date").reset_index(drop=True)
tx.insert(0, "txn_id", np.arange(1, len(tx) + 1))
# small number of confirmed fraud cases (chargebacks), more likely on large foreign-currency online spend
fraud_p = .0008 + .004 * (tx.is_foreign_currency & (tx.amount_eur > 500))
tx["is_fraud"] = rng.random(len(tx)) < fraud_p
tx["txn_date"] = tx.txn_date.dt.date

# ---------------------------------------------------------------- write (drop hidden columns)
plans.drop(columns="_churn_effect").to_csv(OUT / "plans.csv", index=False)
categories.drop(columns=["_freq", "_ticket", "_non_eur"]).to_csv(OUT / "merchant_categories.csv", index=False)
comp_out = companies.drop(columns=["_adoption", "_fx_heavy"])
comp_out["signup_date"] = comp_out.signup_date.dt.date
comp_out["churn_date"] = comp_out.churn_date.dt.date
comp_out.to_csv(OUT / "companies.csv", index=False)
cards_out = cards.drop(columns="_active"); cards_out["issued_date"] = cards_out.issued_date.dt.date
cards_out.to_csv(OUT / "cards.csv", index=False)
tx.to_csv(OUT / "transactions.csv", index=False)
print(f"companies={len(companies)} churned={companies.status.eq('Churned').sum()} cards={len(cards)} txns={len(tx):,}")
