-- ============================================================================
-- Customer Churn Business Analysis - SQL query library
-- ----------------------------------------------------------------------------
-- Target engine : SQLite (also runs on Postgres/MySQL with tiny tweaks noted
--                 inline). Load the data first, e.g. from the project root:
--
--     sqlite3 churn.db
--     .mode csv
--     .import data/telco_customer_churn.csv customers
--
-- Or use scripts/load_sqlite.py which builds churn.db for you (and cleans
-- the TotalCharges text/blank quirk).
--
-- Table: customers(customerID, gender, SeniorCitizen, Partner, Dependents,
--         tenure, PhoneService, MultipleLines, InternetService,
--         OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport,
--         StreamingTV, StreamingMovies, Contract, PaperlessBilling,
--         PaymentMethod, MonthlyCharges, TotalCharges, Churn)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- 0. Headline KPIs - churn rate, customers, monthly revenue at risk
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                    AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)              AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                        AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                                AS total_monthly_revenue,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges
               ELSE 0 END), 2)                                   AS monthly_revenue_lost,
    ROUND(AVG(tenure), 1)                                        AS avg_tenure_months
FROM customers;


-- ----------------------------------------------------------------------------
-- 1. Churn rate (overall split)
-- ----------------------------------------------------------------------------
SELECT
    Churn,
    COUNT(*) AS customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS percentage
FROM customers
GROUP BY Churn;


-- ----------------------------------------------------------------------------
-- 2. Churn by contract type (strongest driver - month-to-month is highest risk)
-- ----------------------------------------------------------------------------
SELECT
    Contract,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
GROUP BY Contract
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 3. Churn by monthly-charge band
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN MonthlyCharges < 40 THEN 'Low (<$40)'
        WHEN MonthlyCharges BETWEEN 40 AND 80 THEN 'Medium ($40-$80)'
        ELSE 'High (>$80)'
    END AS charge_group,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
GROUP BY charge_group
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 4. Churn by tenure cohort (new customers are highest risk)
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN tenure < 12 THEN '0-11 mo (new)'
        WHEN tenure < 24 THEN '12-23 mo'
        WHEN tenure < 48 THEN '24-47 mo'
        ELSE '48+ mo (loyal)'
    END AS tenure_group,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
GROUP BY tenure_group
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 5. Churn by payment method (electronic check underperforms autopay)
-- ----------------------------------------------------------------------------
SELECT
    PaymentMethod,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
GROUP BY PaymentMethod
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 6. Churn by internet service type
-- ----------------------------------------------------------------------------
SELECT
    InternetService,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate,
    ROUND(AVG(MonthlyCharges), 2) AS avg_monthly_charges
FROM customers
GROUP BY InternetService
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 7. Churn by support add-ons (no security / no tech support raises risk)
-- ----------------------------------------------------------------------------
SELECT
    OnlineSecurity,
    TechSupport,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
WHERE InternetService <> 'No'
GROUP BY OnlineSecurity, TechSupport
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 8. Churn by demographics (senior citizen, partner, dependents)
-- ----------------------------------------------------------------------------
SELECT
    CASE WHEN SeniorCitizen = 1 THEN 'Senior' ELSE 'Non-senior' END AS age_group,
    Partner,
    Dependents,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate
FROM customers
GROUP BY age_group, Partner, Dependents
ORDER BY churn_rate DESC;


-- ----------------------------------------------------------------------------
-- 9. Revenue at risk - monthly & annualized recurring revenue lost to churn
-- ----------------------------------------------------------------------------
SELECT
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END), 2)
        AS monthly_revenue_lost,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END) * 12, 2)
        AS annualized_revenue_lost,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END) * 100.0
          / SUM(MonthlyCharges), 2) AS pct_of_total_revenue
FROM customers;


-- ----------------------------------------------------------------------------
-- 10. High-risk customer segment (month-to-month + new + electronic check)
--     This is the single highest-risk combination to target for retention.
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*) AS at_risk_customers,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2)
        AS churn_rate,
    ROUND(SUM(MonthlyCharges), 2) AS monthly_revenue_exposed
FROM customers
WHERE Contract = 'Month-to-month'
  AND tenure < 12
  AND PaymentMethod = 'Electronic check';


-- ----------------------------------------------------------------------------
-- 11. Top 20 highest-value AT-RISK customers still active (retention target list)
-- ----------------------------------------------------------------------------
SELECT
    customerID, Contract, tenure, MonthlyCharges, TotalCharges,
    PaymentMethod, InternetService, OnlineSecurity, TechSupport
FROM customers
WHERE Churn = 'No'
  AND Contract = 'Month-to-month'
ORDER BY MonthlyCharges DESC
LIMIT 20;


-- ----------------------------------------------------------------------------
-- 12. Customer lifetime value proxy by churn status (TotalCharges = tenure x MRC)
-- ----------------------------------------------------------------------------
SELECT
    Churn,
    COUNT(*) AS customers,
    ROUND(AVG(tenure), 1) AS avg_tenure,
    ROUND(AVG(MonthlyCharges), 2) AS avg_monthly_charges,
    ROUND(AVG(TotalCharges), 2) AS avg_total_charges
FROM customers
GROUP BY Churn;
