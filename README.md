# 💳 Corporate Card Spend & Revenue Analytics

**Which customers and spend categories drive a card fintech's revenue, who is about to churn, and is the entry plan priced right?**

An end-to-end analysis for a fictional European spend-management fintech (**Ledgerline**) with 620 SMB customers,
~10,000 corporate cards and ~265,000 transactions (Jan 2025 – Dec 2026).
**SQL** for the data model and KPIs, **Python** (Pandas, scikit-learn) for the churn model and pricing simulation,
**Tableau Public** for the stakeholder dashboard.

🔗 **Live dashboard:** [View the interactive dashboard on Tableau Public]
https://public.tableau.com/app/profile/marvellous.anosike/viz/CardSpendRevenueAnalytics/Story

---

## Results at a glance

| | |
|---|---|
| 📈 **+67% revenue growth** | €1.03M (2025) → €1.73M (2026); card revenue (interchange + FX) **doubled** while subscriptions flattened |
| 🎯 **Churn model AUC 0.78** | The riskiest 20% of accounts contain **54%** of next quarter's churners (random: 20%) |
| 🃏 **#1 churn signal: unused cards** | Card adoption outweighs every other factor, including spend level and plan |
| 💶 **19 accounts outgrew Starter** | Moving them to Pro: **+€18.5k/year** direct revenue, up to **+€12k/year** more if churn falls to Pro levels |
| 🛡️ **Fraud 4× higher** | on foreign-currency advertising and cloud payments vs. domestic spend |

![Revenue mix](images/01_revenue_mix.png)

## How a card fintech makes money (the model behind the data)
1. **Subscriptions:** monthly plan fee (Starter €49 · Pro €199 · Enterprise €699)
2. **Interchange:** ~0.9–1.6% of every card payment, paid by the merchant's bank (varies by category)
3. **FX fees:** a markup on foreign-currency payments (2.0% Starter · 1.0% Pro · 0.5% Enterprise)

Overall, card revenue earns ~**175 basis points** on customer spend.

## Approach
1. **Data model (SQL):** `companies`, `cards`, `transactions`, `plans`, `merchant_categories` in SQLite, plus two views:
   `v_txn_revenue` (revenue per transaction) and `v_company_month` (one row per customer per month with spend and all
   three revenue streams, built with a recursive CTE). Data-quality checks run on every build.
2. **KPIs (SQL):** 7 queries in `sql/analysis/`: revenue mix, ARPA by segment, category economics, cohort retention,
   spend-drop early warnings (window functions), Starter upsell candidates, fraud and decline rates.
3. **Churn model (Python):** logistic regression trained on **six pooled quarter-end snapshots** (1,815 customer-snapshots,
   114 churn events). Features use only past data (no look-ahead), and cross-validation is **grouped by company** so no
   customer appears in both train and test. Every active customer is then scored for churn risk × annual revenue.
4. **Pricing simulation:** revenue impact of moving Starter accounts that spend >€10k/month to Pro
   (+€150 subscription vs. a lower FX fee), plus the retention upside as an upper bound.
5. **Tableau Public:** five extracts in `tableau/` and a step-by-step [build guide](tableau/TABLEAU_GUIDE.md) with exact layout positions.

## Key findings
**1. Advertising and cloud spend earn the most.** Large tickets, often in foreign currency, so they earn both interchange and FX fees.

![Category revenue](images/02_category_revenue.png)

**2. About 1 in 4 customers leaves within 12 months.**

![Cohort retention](images/03_cohort_retention.png)

**3. Unused cards are the strongest churn signal.** Newer customers and FX-heavy customers are also riskier.

![Churn drivers](images/04_churn_drivers.png)

## Recommendations
| Area | Action |
|---|---|
| Retention | Trigger account-manager outreach when card adoption drops below ~40%; prioritise the watch list by revenue at risk |
| Pricing | Add a €10k/month spend cap to Starter with a guided upgrade to Pro, since large accounts pay only €49 |
| Growth | Focus acquisition on marketing, tech and e-commerce customers, whose spend earns the most card revenue |
| Risk | Step-up verification for large foreign-currency advertising and cloud payments |

## Limitations
- Data is **synthetic** (real card data is confidential), generated from documented assumptions in `src/generate_data.py`.
- The churn gap between plans is observational (customers choose their plan), so the retention upside is an upper bound.
- In production the model would be retrained monthly and monitored for drift.

## Repository structure
```
├── data/raw/                 CSV source tables (generated)
├── sql/01_schema.sql         tables, constraints, indexes, analytical views
├── sql/analysis/             7 business-question queries
├── src/generate_data.py      synthetic data generator (documented assumptions)
├── src/build_database.py     loads CSVs into SQLite + data-quality checks
├── src/run_sql_analysis.py   runs all queries → outputs/sql_results/
├── src/build_notebook.py     builds the analysis notebook
├── notebooks/card_spend_revenue_analysis.ipynb   main analysis (executed, with outputs)
├── tableau/                  Tableau-ready extracts + build guide
└── images/                   charts used in this README
```

## Reproduce
```bash
pip install -r requirements.txt
./run_all.sh
```

**Tools:** SQL (SQLite) · Python (Pandas, NumPy, scikit-learn, Matplotlib) · Jupyter · Tableau Public

---
*Author: Marvellous Anosike · BSc Data Science and Digital Business · https://www.linkedin.com/in/marvellous-anosike/ · [Tableau Public](https://public.tableau.com/app/profile/marvellous.anosike/vizzes)*
