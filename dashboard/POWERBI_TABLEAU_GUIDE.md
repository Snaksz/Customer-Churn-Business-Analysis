# Building the Dashboard in Power BI / Tableau

An interactive dashboard is already provided as
**`dashboard/churn_dashboard.html`** (open it in any browser — no install, no
server; 5 tabbed pages: Executive Summary, Customer Segmentation, Churn
Drivers, Revenue at Risk, Recommendations). This guide shows how to reproduce
the same dashboard in **Power BI Desktop** or **Tableau Public** from the same
`data/telco_customer_churn.csv`, so the `.pbix` / `.twbx` deliverable can live
in this folder.

> `.pbix` and `.twbx` are binary formats that must be authored in the desktop
> apps — they can't be generated from a script. The steps below take ~30 minutes.

---

## Data model

Load `data/telco_customer_churn.csv`. One row = one customer. Key columns:

| Column | Type | Use |
|---|---|---|
| `customerID` | Text | unique key |
| `Contract`, `PaymentMethod`, `InternetService` | Text | slicers & category axes — top churn drivers |
| `tenure` | Whole number | months as customer; bucket into cohorts |
| `MonthlyCharges`, `TotalCharges` | Decimal | measures (clean `TotalCharges`: blank text → 0 for tenure-0 rows) |
| `SeniorCitizen`, `Partner`, `Dependents` | 0/1 or Text | demographic segmentation |
| `OnlineSecurity`, `TechSupport`, etc. | Text (Yes/No/No internet service) | support add-on analysis |
| `Churn` | Text (Yes/No) | the target — build every measure as a % of this |

**Data cleaning step (Power Query):** convert `TotalCharges` to Decimal Number;
this will null out the blank rows (new customers with 0 tenure) — replace
nulls with 0.

Add calculated columns for the cohort bands used throughout the dashboard:

```DAX
Tenure Band =
SWITCH(TRUE(),
    customers[tenure] <= 11, "0-11 mo (new)",
    customers[tenure] <= 23, "12-23 mo",
    customers[tenure] <= 47, "24-47 mo",
                              "48+ mo (loyal)")

Charge Band =
SWITCH(TRUE(),
    customers[MonthlyCharges] < 40, "Low (<$40)",
    customers[MonthlyCharges] <= 80, "Medium ($40-$80)",
                                      "High (>$80)")
```

---

## Measures (Power BI DAX)

```DAX
Total Customers        = COUNTROWS(customers)
Churned Customers      = CALCULATE([Total Customers], customers[Churn] = "Yes")
Churn Rate              = DIVIDE([Churned Customers], [Total Customers])
Avg Tenure               = AVERAGE(customers[tenure])
Monthly Revenue (Total)  = SUM(customers[MonthlyCharges])
Monthly Revenue Lost     = CALCULATE([Monthly Revenue (Total)], customers[Churn] = "Yes")
Annualized Revenue Lost  = [Monthly Revenue Lost] * 12
Pct Revenue at Risk      = DIVIDE([Monthly Revenue Lost], [Monthly Revenue (Total)])
```

Tableau equivalents are the same aggregations as calculated fields, e.g.
`Churn Rate = COUNTD(IF [Churn]="Yes" THEN [customerID] END) / COUNTD([customerID])`.

---

## Pages to build (mirrors the HTML dashboard's 5 tabs)

### Page 1 — Executive Summary
- **KPI cards:** Churn Rate, Total Customers, Churned Customers, Monthly
  Revenue Lost, Annualized Revenue Lost, Avg Tenure.
- **Retained vs Churned** — simple bar or donut of `Churn` counts.
- **Key Findings** — a text box summarizing the top 5 drivers (see
  `reports/business_recommendations.md`).

### Page 2 — Customer Segmentation
- **Churn Rate by Tenure Band** — bar, `Tenure Band` vs `Churn Rate`.
- **Churn Rate by Internet Service** — bar, `InternetService` vs `Churn Rate`.
- **CLV proxy table** — `Churn` vs avg tenure / avg MonthlyCharges / avg
  TotalCharges.
- **Demographics table** — `SeniorCitizen` × `Partner` × `Dependents` vs
  churn rate, sorted descending.

### Page 3 — Churn Drivers
- **Churn Rate by Contract Type** — bar, sorted descending (the strongest
  single driver — highlight Month-to-month in red).
- **Churn Rate by Payment Method** — bar, highlight Electronic check.
- **Churn Rate by Charge Band** — bar.
- **Churn Rate by Support Add-ons** — bar of OnlineSecurity × TechSupport
  combinations, filtered to customers who have internet service.

### Page 4 — Revenue at Risk
- **KPI cards:** Monthly/Annualized Revenue Lost, % of Revenue at Risk,
  highest-risk segment size & churn rate & exposure.
- **Annualized Revenue Lost by Contract** — bar, red bars.
- **High-Risk Customers table** — active (`Churn = No`) + `Contract =
  Month-to-month`, sorted by `MonthlyCharges` descending, Top 20-30 rows —
  this is the retention call list.

### Page 5 — Recommendations
- A text/table visual listing the 5-6 recommendations, each tied to the
  finding that motivates it (see `reports/business_recommendations.md`).

Add **slicers** for `Contract`, `PaymentMethod`, `InternetService`, and
`SeniorCitizen` across the whole report.

---

## Formatting to match the reference

Use the same colorblind-safe palette as the HTML dashboard and the Python
charts (see the data-viz palette):

- Primary series (neutral): **blue `#2A78D6`**
- Negative outcome / "churn" / worst bar: **red `#D03B3B`**
- Positive-margin or "good" highlight: **green `#008300`**

Keep bars sorted by value, show data labels, hide chart junk (light
gridlines only, no 3D, no dual axis). Title each visual with the business
question it answers, and reserve red exclusively for the churn/loss metric so
it reads instantly as "bad."

---

## Saving the deliverable

- **Power BI:** `File ▸ Save as` → `dashboard/churn_powerbi_dashboard.pbix`
- **Tableau:** `File ▸ Export Packaged Workbook` → `dashboard/churn_tableau_dashboard.twbx`

Commit that file next to `churn_dashboard.html`. Screenshots for the README
can be taken from either the HTML or the Power BI/Tableau version.
