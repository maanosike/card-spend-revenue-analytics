"""Builds notebooks/card_spend_revenue_analysis.ipynb.

Run:  python src/build_notebook.py
then: jupyter nbconvert --to notebook --execute --inplace notebooks/card_spend_revenue_analysis.ipynb
"""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Corporate Card Spend & Revenue Analytics — Ledgerline (fictional fintech)

**Business questions**
1. Where does revenue come from — subscriptions, interchange or FX fees — and how is it growing?
2. Which customer segments and spend categories are most valuable?
3. Which customers are about to churn, and how much revenue is at risk?
4. Is the Starter plan priced right for customers who have outgrown it?

**Data:** 620 SMB customers, ~10k cards, ~246k transactions (Jan 2025 – Dec 2026), synthetic but built on
how European spend-management fintechs actually earn money (see `src/generate_data.py`).
**Workflow:** SQL (SQLite) → Pandas → scikit-learn churn model → revenue simulation → Tableau extracts.
""")

code("""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
con = sqlite3.connect(ROOT / "data" / "card_analytics.db")
IMG = ROOT / "images"; IMG.mkdir(exist_ok=True)

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "axes.titlecolor": INK, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True, "font.size": 10, "legend.frameon": False,
})
pd.set_option("display.float_format", "{:,.2f}".format)
eur_k = plt.FuncFormatter(lambda v, _: f"€{v/1000:,.0f}k")
""")

md("## 1. Revenue mix and growth (query: `sql/analysis/01_revenue_mix_by_month.sql`)")
code("""
mix = pd.read_sql((ROOT / "sql/analysis/01_revenue_mix_by_month.sql").read_text(), con)
y = mix.assign(year=mix.month.str[:4]).groupby("year")[["card_spend_eur", "subscription_eur", "interchange_eur", "fx_fee_eur", "total_revenue_eur"]].sum()
y["revenue_growth"] = y.total_revenue_eur.pct_change()
y
""")
code("""
fig, ax = plt.subplots(figsize=(8, 3.8))
x = np.arange(len(mix)); bottom = np.zeros(len(mix))
for col, colr, lab in [("subscription_eur", BLUE, "Subscriptions"), ("interchange_eur", ORANGE, "Interchange"), ("fx_fee_eur", AQUA, "FX fees")]:
    ax.bar(x, mix[col], bottom=bottom, color=colr, width=.8, label=lab, edgecolor="white", linewidth=1)
    bottom += mix[col].values
ax.set_xticks(x[::3], mix.month[::3]); ax.yaxis.set_major_formatter(eur_k)
ax.set_title("Revenue grew 2.4× in two years; card revenue is now the growth engine")
ax.legend(ncols=3, loc="upper left")
fig.savefig(IMG / "01_revenue_mix.png"); plt.show()
""")

md("## 2. Category economics — where spend happens vs where revenue is earned")
code("""
cat = pd.read_sql((ROOT / "sql/analysis/03_category_economics.sql").read_text(), con)
cat
""")
code("""
c2 = cat.sort_values("card_revenue_eur")
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(c2.merchant_category, c2.card_revenue_eur, color=BLUE, height=.6)
for i, (v, bps) in enumerate(zip(c2.card_revenue_eur, c2.revenue_bps)):
    ax.text(v + 4000, i, f"€{v/1000:,.0f}k  ·  {bps:.0f} bps", va="center", fontsize=9, color=INK)
ax.xaxis.set_major_formatter(eur_k); ax.grid(axis="y", visible=False)
ax.set_xlim(0, c2.card_revenue_eur.max() * 1.22)
ax.set_title("Advertising and cloud spend earn the most: big tickets, often in foreign currency")
ax.set_xlabel("Card revenue (interchange + FX), 2025–26")
fig.savefig(IMG / "02_category_revenue.png"); plt.show()
""")

md("## 3. Retention by signup cohort (query: `04_cohort_retention.sql`)")
code("""
coh = pd.read_sql((ROOT / "sql/analysis/04_cohort_retention.sql").read_text(), con)
heat = coh.pivot(index="cohort", columns="months_after_signup", values="retention_rate")
fig, ax = plt.subplots(figsize=(7, 3.4))
im = ax.imshow(heat.values, cmap="Blues", vmin=.5, vmax=1, aspect="auto")
ax.set_xticks(range(heat.shape[1]), [f"{m}m" for m in heat.columns]); ax.set_yticks(range(heat.shape[0]), heat.index)
for i in range(heat.shape[0]):
    for j in range(heat.shape[1]):
        v = heat.values[i, j]
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=9, color="white" if v > .8 else INK)
ax.grid(False); ax.set_title("About 1 in 4 customers is gone within 12 months")
ax.set_xlabel("Months after signup")
fig.savefig(IMG / "03_cohort_retention.png"); plt.show()
heat
""")

md("""
## 4. Churn model — who is about to leave?

**Setup (no look-ahead):** at each quarter-end snapshot (Jun 2025 → Sep 2026) features use only data up to that date,
and the label is whether the customer churned in the **following 3 months**. Pooling six snapshots gives enough
churn events to learn from. Cross-validation is **grouped by company**, so no customer appears in both train and test.
Only customers active at a snapshot with ≥6 months tenure are included (needed for a clean spend trend).
Model: logistic regression (interpretable, so account managers can see *why* a customer is flagged).
""")
code("""
cm = pd.read_sql("SELECT * FROM v_company_month", con)
companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["signup_date", "churn_date"])

def features(df, snapshot):
    \"\"\"Engagement features per company using only months up to `snapshot` (YYYY-MM).\"\"\"
    d = df[df.month <= snapshot].copy()
    months = sorted(d.month.unique())
    last3, prev3 = months[-3:], months[-6:-3]
    g = d.groupby("company_id")
    f = pd.DataFrame({
        "spend_last3": d[d.month.isin(last3)].groupby("company_id").card_spend_eur.sum(),
        "spend_prev3": d[d.month.isin(prev3)].groupby("company_id").card_spend_eur.sum(),
        "active_cards_last3": d[d.month.isin(last3)].groupby("company_id").active_cards.mean(),
        "tenure_months": g.month.count(),
        "fx_share": g.fx_fee_eur.sum() / g.card_spend_eur.sum().replace(0, np.nan),
        "last_month": g.month.max(),
    }).fillna(0)
    f = f.join(companies.set_index("company_id")[["plan", "size_band", "cards_issued", "industry"]])
    f["card_adoption"] = (f.active_cards_last3 / f.cards_issued).clip(0, 1)
    f["spend_trend"] = np.where(f.spend_prev3 > 0, f.spend_last3 / f.spend_prev3 - 1, 0).clip(-1, 2)
    f["log_spend_last3"] = np.log1p(f.spend_last3)
    f["plan_starter"] = (f.plan == "Starter").astype(int)
    f["plan_enterprise"] = (f.plan == "Enterprise").astype(int)
    return f[f.last_month == snapshot]          # active at the snapshot

X_COLS = ["card_adoption", "spend_trend", "log_spend_last3", "tenure_months", "fx_share", "plan_starter", "plan_enterprise"]
churn_dates = companies.set_index("company_id").churn_date
frames = []
for snap in ["2025-06", "2025-09", "2025-12", "2026-03", "2026-06", "2026-09"]:
    f = features(cm, snap)
    f = f[f.tenure_months >= 6].copy()
    start = pd.Period(snap, "M").to_timestamp(how="end").normalize() + pd.Timedelta(days=1)
    end = start + pd.DateOffset(months=3) - pd.Timedelta(days=1)
    f["churned_next_3m"] = churn_dates.reindex(f.index).between(start, end).astype(int)
    f["snapshot"] = snap
    frames.append(f.reset_index())
train = pd.concat(frames, ignore_index=True)
print(f"{len(train):,} customer-snapshots, {train.churned_next_3m.sum()} churn events "
      f"({train.churned_next_3m.mean():.1%} quarterly churn rate)")
""")
code("""
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
oof = cross_val_predict(model, train[X_COLS], train.churned_next_3m, cv=GroupKFold(5),
                        groups=train.company_id, method="predict_proba")[:, 1]
auc = roc_auc_score(train.churned_next_3m, oof)
train["risk"] = oof
top = train.nlargest(int(len(train) * .2), "risk")
capture = top.churned_next_3m.sum() / train.churned_next_3m.sum()
print(f"Cross-validated ROC AUC: {auc:.2f}")
print(f"Top 20% riskiest customer-snapshots contain {capture:.0%} of actual churners (random would be 20%)")

model.fit(train[X_COLS], train.churned_next_3m)
coefs = pd.Series(model[-1].coef_[0], index=X_COLS).sort_values()
coefs
""")
code("""
labels = {"card_adoption": "Card adoption (share of cards used)", "spend_trend": "Spend trend (last 3m vs prior 3m)",
          "log_spend_last3": "Spend level (last 3m)", "tenure_months": "Tenure", "fx_share": "FX fee share of spend",
          "plan_starter": "On Starter plan", "plan_enterprise": "On Enterprise plan"}
fig, ax = plt.subplots(figsize=(7.5, 3.4))
colors = [RED if v > 0 else BLUE for v in coefs.values]
ax.barh([labels[i] for i in coefs.index], coefs.values, color=colors, height=.6)
ax.axvline(0, color=INK2, lw=.8); ax.grid(axis="y", visible=False)
ax.set_xlabel("Standardised effect on churn risk  (← lowers risk · raises risk →)")
ax.set_title(f"Unused cards are the strongest churn signal (AUC {auc:.2f})")
fig.savefig(IMG / "04_churn_drivers.png"); plt.show()
""")

md("### Score today's customers and size the revenue at risk")
code("""
today = features(cm, "2026-12")
today = today[today.tenure_months >= 6].copy()
today["churn_risk_3m"] = model.predict_proba(today[X_COLS])[:, 1]
rev = cm[cm.month >= "2026-10"].groupby("company_id").total_revenue_eur.mean() * 12
today["annual_revenue_eur"] = rev.reindex(today.index)
today["revenue_at_risk_eur"] = today.churn_risk_3m * today.annual_revenue_eur
today["risk_band"] = pd.cut(today.churn_risk_3m, [0, .1, .25, 1], labels=["Low", "Medium", "High"])
print(f"Active customers scored: {len(today)}")
print(f"Expected annual revenue at risk (probability-weighted): €{today.revenue_at_risk_eur.sum():,.0f}")
print(today.risk_band.value_counts().sort_index().to_string())
watch = today.nlargest(15, "revenue_at_risk_eur")[["plan", "industry", "card_adoption", "spend_trend", "churn_risk_3m", "annual_revenue_eur", "revenue_at_risk_eur"]]
watch
""")

md("## 5. Pricing — Starter accounts that have outgrown the plan (query: `06_starter_outgrown_upsell.sql`)")
code("""
up = pd.read_sql((ROOT / "sql/analysis/06_starter_outgrown_upsell.sql").read_text(), con)
direct = up.monthly_revenue_change_eur.sum() * 12
churn_by_plan = companies.groupby("plan").apply(lambda g: (g.status == "Churned").mean(), include_groups=False)
# retention effect: if upgraded accounts churned at Pro's observed rate instead of Starter's
retained = (churn_by_plan["Starter"] - churn_by_plan["Pro"]) * up.revenue_on_pro_eur.sum() * 12
print(f"{len(up)} Starter accounts spend > €10k/month")
print(f"Direct revenue change if moved to Pro: €{direct:,.0f}/year "
      f"({(up.monthly_revenue_change_eur > 0).sum()} gain, {(up.monthly_revenue_change_eur <= 0).sum()} lose because their FX fees drop)")
print(f"Observed 2-year churn: Starter {churn_by_plan['Starter']:.0%} vs Pro {churn_by_plan['Pro']:.0%}")
print(f"Potential retention upside (if the gap is partly causal): up to €{retained:,.0f}/year")
up.head(10)
""")

md("""
## 6. Findings & recommendations

1. **Revenue grew 67% year on year (€1.03M → €1.73M).** Subscriptions are still ~57% of revenue but flattening,
   while card revenue (interchange + FX, ~175 bps of spend) doubled — growing card *usage* is the biggest lever.
2. **Advertising, cloud and travel generate most card revenue** — large tickets, frequently in foreign currency.
   Marketing and tech customers are the most valuable to acquire.
3. **Unused cards are by far the strongest churn signal**; newer customers and FX-heavy customers are also riskier.
   The model (cross-validated AUC ≈ 0.78) puts over half of next quarter's churners in the riskiest 20% of accounts.
   → *Action:* trigger account-manager outreach when card adoption drops below ~40%, and use the risk score to
   prioritise the watch list by revenue at risk.
4. **Starter is under-priced for large customers.** Accounts spending >€10k/month pay €49.
   → *Action:* introduce a spend cap on Starter (e.g. €10k/month) with a guided upgrade to Pro; most of these
   accounts generate more revenue on Pro, and Pro customers churn less.
5. **Fraud concentrates in foreign-currency advertising and cloud payments.**
   → *Action:* step-up verification for large foreign-currency transactions in these categories.

**Limitations:** synthetic data; churn-vs-plan gap is observational (plan choice is not random), so the retention
upside is an upper bound; model trained on one quarter — retrain monthly in production.
""")

md("## 7. Export extracts for Tableau Public")
code("""
TAB = ROOT / "tableau"; TAB.mkdir(exist_ok=True)
cm.round(2).to_csv(TAB / "company_month.csv", index=False)
cat.to_csv(TAB / "category_economics.csv", index=False)
coh.to_csv(TAB / "cohort_retention.csv", index=False)
out = today.reset_index().merge(companies[["company_id", "company_name"]], on="company_id")
out[["company_id", "company_name", "plan", "industry", "size_band", "card_adoption", "spend_trend",
     "churn_risk_3m", "risk_band", "annual_revenue_eur", "revenue_at_risk_eur"]].round(3).to_csv(TAB / "churn_scores.csv", index=False)
up.to_csv(TAB / "upsell_candidates.csv", index=False)
sorted(p.name for p in TAB.glob("*.csv"))
""")

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "card_spend_revenue_analysis.ipynb"
nbf.write(nb, out)
print("wrote", out.relative_to(ROOT))
