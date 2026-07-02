# Customer Churn — Business Recommendations

**Prepared for:** Management / Customer Success & Retention Leadership
**Dataset:** 7,043 customers (synthetic, modeled on the Telco Customer Churn dataset)
**Author:** Business Analytics
**Sources:** `data/telco_customer_churn.csv` → SQL (`sql/churn_analysis_queries.sql`) → Python (`notebooks/churn_analysis.ipynb`) → Excel (`excel/churn_analysis.xlsx`) → Dashboard (`dashboard/`)

> All figures below are generated directly from the data by `scripts/analyze.py`
> and stored in `reports/metrics.json`, so this report stays in sync with the source.

---

## 1. Executive summary

| KPI | Value |
|---|---:|
| Total customers | **7,043** |
| Churned customers | **1,931** |
| Churn rate | **27.4%** |
| Active customers | **5,112** |
| Monthly revenue lost to churn | **$176,036** |
| Annualized revenue lost | **$2.11M** |
| % of total revenue at risk | **31.2%** |
| Average customer tenure | **32.2 months** |

Just over a quarter of customers have churned, and because churned customers
skew toward higher monthly bills, they account for a **disproportionate 31.2%**
share of monthly recurring revenue — more than their 27.4% share of headcount.
Five findings below explain who is leaving and why, followed by concrete,
prioritized recommendations.

---

## 2. Key findings

### Finding 1 — Contract type is the single strongest driver
Month-to-month customers churn at **44.5%**, versus **20.0%** for one-year and
just **8.1%** for two-year contracts.

| Contract | Customers | Churned | Churn Rate |
|---|---:|---:|---:|
| Month-to-month | 3,139 | 1,396 | **44.5%** |
| One year | 1,825 | 367 | 20.1% |
| Two year | 2,079 | 168 | **8.1%** |

**Implication:** every customer moved from month-to-month to an annual
contract is worth roughly a 5x reduction in churn odds.

### Finding 2 — New customers are the highest-risk cohort in their first year
Customers in months 0–11 churn at **32.4%**, and the 12–23 month cohort peaks
at **34.2%** — both well above the 21.8% rate for customers who make it past 4
years. The first two years are the danger zone.

| Tenure Cohort | Customers | Churn Rate |
|---|---:|---:|
| 0–11 mo (new) | 2,399 | 32.4% |
| 12–23 mo | 806 | **34.2%** |
| 24–47 mo | 1,278 | 24.9% |
| 48+ mo (loyal) | 2,560 | 21.9% |

### Finding 3 — Electronic check payers churn the most
Electronic check payers churn at **33.1%**, versus 23.6%–25.9% for the three
autopay/mailed alternatives.

| Payment Method | Customers | Churn Rate |
|---|---:|---:|
| Electronic check | 2,403 | **33.1%** |
| Bank transfer (automatic) | 1,569 | 25.9% |
| Mailed check | 1,553 | 23.8% |
| Credit card (automatic) | 1,518 | 23.6% |

### Finding 4 — High monthly charges and Fiber optic internet correlate with churn
Customers paying **>$80/month churn at 35.7%**, nearly 4x the 8.98% rate for
customers under $40/month. Fiber optic internet customers — the highest-ARPU
product at an average $102.66/month — churn at **39.0%**, versus 25.1% for DSL
and just 7.7% for customers with no internet service.

| Segment | Churn Rate |
|---|---:|
| Monthly charges > $80 | **35.7%** |
| Monthly charges $40–$80 | 19.3% |
| Monthly charges < $40 | 9.0% |
| Fiber optic internet | **39.0%** |
| DSL internet | 25.1% |
| No internet service | 7.7% |

Lack of support add-ons compounds the risk: customers with **neither Online
Security nor Tech Support churn at 36.3%**, roughly 1.4x the 26.2% rate for
customers with both.

### Finding 5 — A small, identifiable segment carries outsized risk
The intersection of the three strongest drivers — **month-to-month contract +
tenure under 12 months + Electronic check payment** — is 432 customers (6.1%
of the base) churning at **53.2%**, exposing **$34,073/month ($408,873/year)**
in revenue. This is the highest-leverage retention target.

Revenue lost is concentrated the same way: month-to-month customers alone
account for **$125,963/month ($1.51M/year)** of the $176,036/month total lost
— 72% of all revenue at risk despite being 45% of the customer base.

| Contract | Monthly Revenue Lost | Annualized Revenue Lost |
|---|---:|---:|
| Month-to-month | **$125,963** | **$1.51M** |
| One year | $33,955 | $407,456 |
| Two year | $16,119 | $193,426 |

---

## 3. Recommendations

Each recommendation ties to a finding, with the expected effect.

1. **Offer discounts / incentives to move high-risk month-to-month customers
   to annual contracts (Finding 1, 5).** This is the highest-leverage single
   move available — month-to-month drives 72% of all revenue at risk.

2. **Build a 3-month onboarding & support program for new customers (Finding
   2).** Proactive check-ins, usage tips, and an early-warning outreach at day
   60–90 target the first-year churn spike (32.4%) and the 12–23 month peak
   (34.2%).

3. **Push autopay adoption over electronic check (Finding 3).** A one-time
   incentive (e.g., a bill credit) to switch from electronic check to bank
   transfer or credit card autopay should meaningfully cut churn for the
   2,403 customers on that payment method.

4. **Introduce loyalty benefits at the 6- and 12-month marks (Finding 2).**
   Structured perks (bill credit, upgrade, priority support) timed just
   before the highest-risk window reduces the incentive to leave right when
   risk peaks.

5. **Review Fiber optic pricing and bundle free security/tech-support
   add-ons (Finding 4).** Fiber optic is the highest-revenue product but also
   the highest-churn — a modest price adjustment or a bundled support add-on
   at no extra cost should improve retention without cannibalizing ARPU.

6. **Stand up a targeted retention campaign for the 432-customer high-risk
   segment (Finding 5).** This segment alone represents $408,873/year in
   exposure at a 53.2% churn rate — concentrate the first wave of retention
   spend here for the fastest payback.

---

## 4. Next steps & caveats

- **Data:** this analysis uses a synthetic dataset (`scripts/generate_data.py`)
  built to resemble the well-known Telco Customer Churn dataset's structure and
  drivers. Swap in real customer data with the same columns and every artifact
  regenerates unchanged.
- **Refresh:** re-run `python3 scripts/run_all.py` to rebuild the metrics,
  charts, Excel workbook, and dashboard from the latest CSV.
- **Further analysis worth doing:** a proper churn-prediction model (logistic
  regression / gradient boosting) to score every active customer's churn
  probability, A/B testing the contract-incentive offer, and a cohort
  retention-curve analysis by signup month.
