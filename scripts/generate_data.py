"""
Generate a realistic synthetic Telco-style customer churn dataset for the
Customer Churn Business Analysis project.

Modeled on the well-known "Telco Customer Churn" dataset (IBM / Kaggle):
7,043 customers, 21 columns, ~26.6% churn rate. Rather than scrape Kaggle,
this generates data with the SAME columns and the SAME underlying churn
drivers seen in the real dataset, via a logistic churn-probability model:

  * Contract type   -> month-to-month customers churn far more than
                        one/two-year contracts (the single strongest driver).
  * Tenure           -> new customers (< 12 months) are highest risk;
                        risk falls sharply the longer they stay.
  * Monthly charges  -> higher bills increase churn risk.
  * Internet service -> Fiber optic customers churn more (price-sensitive,
                        despite being the "premium" product); no internet
                        service churns least.
  * Payment method   -> electronic check payers churn more than customers
                        on autopay (bank transfer / credit card).
  * Support add-ons  -> no OnlineSecurity / no TechSupport raises risk.
  * Demographics     -> senior citizens, and customers without a partner or
                        dependents, churn somewhat more.

Output: data/telco_customer_churn.csv  (one row per customer)

Run:  python3 scripts/generate_data.py
"""

import os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(7)
N_CUSTOMERS = 7043

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "telco_customer_churn.csv")

# ----------------------------------------------------------------------
# Reference dimensions
# ----------------------------------------------------------------------
CONTRACTS = ["Month-to-month", "One year", "Two year"]
CONTRACT_WEIGHTS = [0.55, 0.21, 0.24]

INTERNET = ["Fiber optic", "DSL", "No"]
INTERNET_WEIGHTS = [0.44, 0.34, 0.22]

PAYMENT = ["Electronic check", "Mailed check", "Bank transfer (automatic)",
           "Credit card (automatic)"]
PAYMENT_WEIGHTS = [0.34, 0.23, 0.22, 0.21]

YESNO = ["Yes", "No"]


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def main():
    n = N_CUSTOMERS
    customer_id = [f"{RNG.integers(1000,9999)}-{''.join(RNG.choice(list('ABCDEFGHJKLMNPQRSTUVWXYZ'), 5))}"
                   for _ in range(n)]

    gender = RNG.choice(["Male", "Female"], size=n)
    senior = RNG.choice([0, 1], size=n, p=[0.84, 0.16])
    partner = RNG.choice(YESNO, size=n, p=[0.48, 0.52])
    dependents = np.where(partner == "Yes",
                           RNG.choice(YESNO, size=n, p=[0.55, 0.45]),
                           RNG.choice(YESNO, size=n, p=[0.12, 0.88]))

    # tenure: skewed toward both very new and long-term customers (bathtub),
    # like the real dataset
    tenure = RNG.choice(
        np.arange(0, 73),
        size=n,
        p=_bathtub_weights(73),
    )

    contract = RNG.choice(CONTRACTS, size=n, p=CONTRACT_WEIGHTS)
    # long-tenure customers are more likely to be on longer contracts
    long_tenure_mask = tenure >= 24
    contract = np.where(
        long_tenure_mask & (RNG.random(n) < 0.35),
        RNG.choice(["One year", "Two year"], size=n, p=[0.45, 0.55]),
        contract,
    )

    phone_service = RNG.choice(YESNO, size=n, p=[0.90, 0.10])
    multiple_lines = np.where(
        phone_service == "No", "No phone service",
        RNG.choice(YESNO, size=n, p=[0.42, 0.58]))

    internet_service = RNG.choice(INTERNET, size=n, p=INTERNET_WEIGHTS)

    def addon(base_yes_p):
        val = np.where(
            internet_service == "No", "No internet service",
            RNG.choice(YESNO, size=n, p=[base_yes_p, 1 - base_yes_p]))
        return val

    online_security = addon(0.35)
    online_backup = addon(0.40)
    device_protection = addon(0.40)
    tech_support = addon(0.35)
    streaming_tv = addon(0.45)
    streaming_movies = addon(0.45)

    paperless = RNG.choice(YESNO, size=n, p=[0.59, 0.41])
    payment_method = RNG.choice(PAYMENT, size=n, p=PAYMENT_WEIGHTS)

    # ---- monthly charges: base fee + service add-ons ------------------
    base = np.where(internet_service == "Fiber optic", 70.0,
            np.where(internet_service == "DSL", 45.0, 20.0))
    base += np.where(phone_service == "Yes", 20.0, 0.0)
    for addon_col, fee in [(online_security, 5), (online_backup, 5),
                           (device_protection, 5), (tech_support, 5),
                           (streaming_tv, 8), (streaming_movies, 8)]:
        base += np.where(addon_col == "Yes", fee, 0.0)
    monthly_charges = np.round(base + RNG.normal(0, 4, size=n), 2)
    monthly_charges = np.clip(monthly_charges, 18.25, 140.0)

    total_charges = np.round(monthly_charges * np.maximum(tenure, 1)
                              * (1 + RNG.normal(0, 0.02, size=n)), 2)
    # replicate the real dataset's data-quality quirk: brand-new customers
    # (tenure == 0) sometimes have a blank TotalCharges
    total_charges_str = total_charges.astype(object)
    zero_tenure_idx = np.where(tenure == 0)[0]
    blank_idx = RNG.choice(zero_tenure_idx, size=min(11, len(zero_tenure_idx)),
                           replace=False) if len(zero_tenure_idx) else []
    for i in zero_tenure_idx:
        total_charges_str[i] = monthly_charges[i]
    for i in blank_idx:
        total_charges_str[i] = " "

    # ------------------------------------------------------------------
    # Churn probability model (logistic) — this is what makes the
    # downstream analysis find real, defensible drivers.
    # ------------------------------------------------------------------
    logit = -2.05
    logit += np.where(contract == "Month-to-month", 1.15,
              np.where(contract == "One year", -0.25, -1.35))
    logit += -0.05 * np.minimum(tenure, 60) / 5          # risk falls with tenure
    logit += 0.014 * (monthly_charges - 65)               # pricier -> riskier
    logit += np.where(internet_service == "Fiber optic", 0.45,
              np.where(internet_service == "No", -0.55, -0.05))
    logit += np.where(payment_method == "Electronic check", 0.45, -0.10)
    logit += np.where(online_security == "No", 0.28, 0.0)
    logit += np.where(tech_support == "No", 0.28, 0.0)
    logit += np.where(senior == 1, 0.30, 0.0)
    logit += np.where(partner == "No", 0.15, 0.0)
    logit += np.where(dependents == "No", 0.10, 0.0)
    logit += np.where(paperless == "Yes", 0.20, 0.0)
    logit += RNG.normal(0, 0.35, size=n)                  # noise

    churn_prob = sigmoid(logit)
    churn = np.where(RNG.random(n) < churn_prob, "Yes", "No")

    df = pd.DataFrame({
        "customerID": customer_id,
        "gender": gender,
        "SeniorCitizen": senior,
        "Partner": partner,
        "Dependents": dependents,
        "tenure": tenure,
        "PhoneService": phone_service,
        "MultipleLines": multiple_lines,
        "InternetService": internet_service,
        "OnlineSecurity": online_security,
        "OnlineBackup": online_backup,
        "DeviceProtection": device_protection,
        "TechSupport": tech_support,
        "StreamingTV": streaming_tv,
        "StreamingMovies": streaming_movies,
        "Contract": contract,
        "PaperlessBilling": paperless,
        "PaymentMethod": payment_method,
        "MonthlyCharges": monthly_charges,
        "TotalCharges": total_charges_str,
        "Churn": churn,
    })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    df.to_csv(OUT, index=False)

    churn_rate = (df["Churn"] == "Yes").mean()
    print(f"Wrote {len(df):,} rows -> {OUT}")
    print(f"Churn rate: {churn_rate:.1%}  ({(df['Churn']=='Yes').sum():,} churned)")
    print(f"Blank TotalCharges (data-quality quirk): {(df['TotalCharges']==' ').sum()}")
    print("Churn rate by contract:")
    print(df.groupby("Contract")["Churn"].apply(lambda s: (s == "Yes").mean().round(3)))


def _bathtub_weights(n):
    """Weight distribution over tenure 0..n-1: high at the start (new
    customers churn/join constantly), dips mid-range, rises again for
    long-tenured loyal customers."""
    x = np.arange(n)
    w = 1.6 * np.exp(-x / 8) + 0.5 * np.exp(-(x - (n - 1)) ** 2 / (2 * 20 ** 2)) + 0.15
    return w / w.sum()


if __name__ == "__main__":
    main()
