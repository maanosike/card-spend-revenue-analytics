# Career kit: Card Spend & Revenue Analytics

## CV bullets (pick 2–3)
- Analysed ~265k corporate-card transactions for a fintech with 620 SMB customers using **SQL, Python and Tableau**; showed that card revenue (interchange + FX) doubled year on year and is now the main growth driver.
- Built a **churn model** (logistic regression, pooled snapshots, company-grouped cross-validation, AUC 0.78) that puts 54% of next-quarter churners in the riskiest 20% of accounts; identified unused cards as the strongest churn signal.
- Ran a **pricing analysis** of the entry plan: identified 19 accounts that had outgrown it, worth +€18.5k/year in direct revenue, with up to €12k/year more from lower churn.
- Designed a SQLite data model with revenue views (recursive CTEs, window functions) and automated data-quality checks.

## LinkedIn project entry
**Project name:** `Corporate Card Spend & Revenue Analytics (SQL, Python, Tableau)`

**Description:**
```
End-to-end revenue analysis for a European corporate-card fintech: 620 SMB customers, ~10k cards, ~265k transactions.

• Modelled the three revenue streams (subscriptions, interchange, FX fees) in a SQLite schema with revenue views and data-quality checks; wrote 7 KPI queries (CTEs, window functions, cohort retention).
• Built a churn model in Python (logistic regression on pooled quarterly snapshots, company-grouped cross-validation, AUC 0.78) and scored every account for revenue at risk.
• Found that unused cards are the strongest churn signal and that card revenue doubled year on year while subscriptions flattened.
• Pricing: identified 19 Starter accounts that have outgrown the plan; moving them to Pro adds ~€18.5k/year, plus up to €12k/year from lower churn.
• Presented in an interactive Tableau Public story (revenue overview, churn watchlist, upsell list).

Data is synthetic (real card data is confidential) and generated from documented assumptions about how spend-management fintechs earn revenue.
```
**Skills:** SQL · Python (Programming Language) · Tableau · Machine Learning · Pricing Strategy

## Interview pitch (60 seconds)
"Card fintechs like Payhawk or Moss earn money three ways: subscriptions, interchange on every card payment, and FX
fees. I modelled all three for a fictional fintech with 620 customers and asked where revenue comes from, who's about
to leave, and whether the entry plan is priced right. Card revenue doubled while subscriptions flattened, so card
usage is the lever. My churn model showed unused cards are the strongest warning sign, so the practical action is
outreach when card adoption drops. And 19 customers spending over €10k a month were still on the €49 plan, so I
proposed a spend cap with a guided upgrade."

## Likely interview questions
- *Why pool several snapshots?* One quarter had too few churn events to learn from. Pooling six quarter-ends gave 114 events, and grouping the cross-validation by company prevents the same customer appearing in train and test.
- *Why logistic regression and not a more complex model?* Account managers need to know *why* a customer is flagged. With an AUC of 0.78, interpretability was worth more than a small accuracy gain.
- *Is the retention upside real?* It's an upper bound. Customers choose their plan, so the churn gap between plans isn't purely caused by the plan. I'd test it with a pilot.
- *What's interchange?* A fee the merchant's bank pays the card issuer on each payment, roughly 1–1.6% for commercial cards in Europe in this model.

## Publishing checklist
- [ ] New GitHub repo `card-spend-revenue-analytics`: upload, make it public, pin it
- [ ] Build and publish the Tableau story (`tableau/TABLEAU_GUIDE.md`)
- [ ] Paste the Tableau link and your LinkedIn URL into the README
- [ ] Add the project on LinkedIn with both links (desktop works best)
