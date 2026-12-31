# Tableau Public build guide (Floating layout, exact positions)

Two dashboards + a 2-page story. Same method as the ticket project, with the lessons built in.

**Before you start**
- Menu bar hidden? Tableau is in full screen: move the mouse to the top edge, or press **Cmd + Ctrl + F**.
- "Right-click" on a Mac = **two-finger click** (or Control + click).
- Use **Reference Line** from the Analytics pane only. Don't drag *Average Line*; that's what created the extra "Average" lines last time.

---

## 1. Connect the data
1. Open Tableau Public → **Text file** → `company_month.csv`.
2. **Cmd + D** → Text file → add each of: `category_economics.csv`, `cohort_retention.csv`, `churn_scores.csv`, `upsell_candidates.csv`.
   Add each one as its **own data source**. Don't drag them onto the canvas.

## 2. Calculated fields (data source: company_month)
Right-click an empty spot in the Data pane → **Create Calculated Field**:

| Name | Formula |
|---|---|
| `Month Date` | `DATEPARSE("yyyy-MM", [Month])` |
| `Total Revenue` | `SUM([Total Revenue Eur])` |
| `Card Revenue` | `SUM([Interchange Eur]) + SUM([Fx Fee Eur])` |
| `Take Rate bps` | `10000 * [Card Revenue] / SUM([Card Spend Eur])` |
| `Active Customers` | `COUNTD([Company Id])` |

Number formats: right-click each field → **Default Properties → Number Format**:
- **Total Revenue, Card Revenue:** Currency (Custom), prefix `€`, display units **Thousands (K)**, 0 decimals.
- **Take Rate bps:** Number, 0 decimals, suffix ` bps`.

## 3. Sheets (data source shown in brackets)

**KPI tiles (company_month)**: four sheets, each a single big number:
1. Drag the measure onto **Text** in the Marks box.
2. Click **Text → …** and type the label on the first line, with the measure on the second.
3. Set the label to 12pt grey and the number to 24pt bold.
4. Drag **Month Date** to Filters → **Years** → tick 2026.

| Sheet name | Measure | Label |
|---|---|---|
| `KPI Revenue` | Total Revenue | Revenue 2026 |
| `KPI Card Revenue` | Card Revenue | Card revenue 2026 |
| `KPI Take Rate` | Take Rate bps | Card take rate |
| `KPI Customers` | Active Customers | Customers (2026) |

**Revenue Mix (company_month)**
1. Columns: **Month Date**. Click the pill's arrow → **Month** (the second, continuous one).
2. Rows: **Measure Values**. In the *Measure Values* box, remove everything except SUM(Subscription Eur), SUM(Interchange Eur) and SUM(Fx Fee Eur).
3. Marks: **Bar**. Drag **Measure Names** onto **Color**.
4. Title: `Revenue grew 2.4× in two years; card revenue is now the growth engine`.

**Category Economics (category_economics)**
1. Rows: **Merchant Category**. Columns: **Card Revenue Eur**.
2. Sort descending (the sort icon in the toolbar).
3. Drag **Revenue Bps** onto **Label**.
4. Title: `Advertising and cloud spend earn the most`.

**Cohort Heatmap (cohort_retention)**
1. Rows: **Cohort**. Columns: **Months After Signup**, set to **Dimension** (two-finger click → Dimension).
2. Marks: **Square**. Drag **Retention Rate** onto **Color** (Blue) and onto **Label**.
3. Format Retention Rate as Percentage, 0 decimals.
4. Title: `About 1 in 4 customers is gone within 12 months`.

**Risk vs Revenue (churn_scores)**
1. Columns: **Annual Revenue Eur**. Rows: **Churn Risk 3m**.
2. Two-finger click each pill → **Dimension**, so each customer is one dot.
3. Marks: **Circle**. Drag **Risk Band** onto **Color**: Low = grey, Medium = orange, High = red.
4. Drag **Company Name** and **Plan** onto **Tooltip**.
5. Title: `Churn risk vs account value: top-right = call first`.

**Churn Watchlist (churn_scores)**
1. Rows: **Company Name**, **Plan**, **Industry**.
2. Double-click **Revenue At Risk Eur**, **Churn Risk 3m** and **Card Adoption**.
3. Drag **Company Name** to Filters → **Top** tab → By field → Top **15** by **Revenue At Risk Eur**.
4. Sort by Revenue At Risk, descending.
5. Title: `Watchlist: 15 accounts with the most revenue at risk`.

**Upsell Candidates (upsell_candidates)**
1. Rows: **Company Name**, **Industry**, **Size Band**.
2. Double-click **Avg Monthly Spend Eur**, **Revenue On Starter Eur**, **Revenue On Pro Eur** and **Monthly Revenue Change Eur**.
3. Title: `19 Starter accounts spend over €10k/month: move them to Pro`.

## 4. Dashboard 1: "Revenue Overview" (Fixed 1200 × 900, Floating)
1. New Dashboard → **Size: Fixed, Custom 1200 × 900** → tick **Show dashboard title** → title `Card Revenue Overview`.
2. Click **Floating** at the bottom left.
3. Drag each sheet in, then type its position in the **Layout** tab:

| Item | x | y | w | h |
|---|---|---|---|---|
| KPI Revenue | 10 | 60 | 290 | 90 |
| KPI Card Revenue | 305 | 60 | 290 | 90 |
| KPI Take Rate | 600 | 60 | 290 | 90 |
| KPI Customers | 895 | 60 | 295 | 90 |
| Revenue Mix | 10 | 160 | 1180 | 330 |
| Category Economics | 10 | 500 | 585 | 390 |
| Cohort Heatmap | 605 | 500 | 585 | 390 |
| Measure Names legend | 620 | 10 | 370 | 45 |

4. In the Layout tab's **Item hierarchy**, delete every extra legend and filter. Delete only items with a funnel or list icon, never a chart icon.
5. Untick **Show title** on the four KPI tiles (their label is already inside the number).
6. Set each chart to **Entire View** (the toolbar dropdown).
7. Click the legend → ▾ → **Arrange Items → Single Row**.

## 5. Dashboard 2: "Risk & Pricing"
Title `Churn Risk & Pricing Opportunities`, same size, Floating:

| Item | x | y | w | h |
|---|---|---|---|---|
| Risk vs Revenue | 10 | 60 | 585 | 400 |
| Churn Watchlist | 605 | 60 | 585 | 400 |
| Upsell Candidates | 10 | 470 | 1180 | 420 |
| Risk Band legend | 700 | 10 | 290 | 45 |

## 6. Story & publish
1. **New Story** → size Custom **1220 × 1010** → title `Where a card fintech's revenue comes from and where it leaks`.
2. Point 1: **Card Revenue Overview**. Caption: `1. Card revenue doubled; advertising & cloud spend earn the most`.
3. Point 2 (**New Blank Point**): **Churn Risk & Pricing Opportunities**. Caption: `2. Unused cards predict churn; 19 accounts have outgrown Starter`.
4. Two-finger click the Story tab → **Hide All Sheets**. Drag Story to the far left. Press **Cmd + S**.
5. On public.tableau.com:
   - Scroll below the viz → **Edit Details** → description (under 230 characters):
     `Card fintech revenue analysis (synthetic data): SQL, Python churn model (AUC 0.78) and Tableau. Card revenue doubled; unused cards predict churn; 19 Starter accounts should move to Pro.`
   - **External link:** your GitHub repo URL.
