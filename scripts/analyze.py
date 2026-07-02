"""
Core analysis for the Customer Churn Business Analysis project.

Loads data/telco_customer_churn.csv, computes every metric the project
reports on, writes the numbers to reports/metrics.json (so the Markdown
report, README, and dashboard stay in sync with the data), and renders a set
of clean chart PNGs into assets/ for use in the report.

Charts follow a validated, colorblind-safe palette (see dataviz palette):
single-hue bars sorted by magnitude with direct value labels, a recessive
grid, and status red reserved for "churn" (the bad outcome).

Run:  python3 scripts/analyze.py
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ----------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "telco_customer_churn.csv")
ASSETS = os.path.join(ROOT, "assets")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(ASSETS, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

# ----------------------------------------------------------------------
# Validated palette (dataviz reference instance, light mode)
# ----------------------------------------------------------------------
BLUE = "#2a78d6"
AQUA = "#1baf7a"
GREEN = "#008300"
RED = "#d03b3b"      # status: critical -> "churned"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SURFACE = "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": INK,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK2,
    "xtick.color": MUTED,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
})


def usd(x):
    if abs(x) >= 1_000_000:
        return f"${x/1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"${x/1_000:.1f}K"
    return f"${x:,.0f}"


def pct_fmt(x):
    return f"{x:.1f}%"


def hbar(series, title, fname, color=BLUE, fmt=pct_fmt, highlight_max=False):
    """Horizontal bar, sorted ascending so the largest is on top, with
    direct value labels at the end of each bar."""
    series = series.sort_values()
    fig, ax = plt.subplots(figsize=(8, max(3, 0.5 * len(series) + 1.2)))
    colors = [color] * len(series)
    if highlight_max:
        # highest value (worst churn) rendered in red, rest in blue
        max_idx = series.values.argmax()
        colors = [RED if i == max_idx else BLUE for i in range(len(series))]
    bars = ax.barh(series.index.astype(str), series.values,
                   color=colors, height=0.6, zorder=3)
    ax.set_title(title, color=INK, fontsize=13, fontweight="bold",
                 loc="left", pad=12)
    ax.grid(axis="y", visible=False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    span = series.max() - min(0, series.min())
    for b, v in zip(bars, series.values):
        ax.text(v + 0.015 * span, b.get_y() + b.get_height()/2,
                fmt(v), va="center", ha="left", color=INK2, fontsize=10)
    ax.margins(x=0.20)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, fname), dpi=130)
    plt.close(fig)


def main():
    df = pd.read_csv(CSV)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    df["is_churn"] = (df["Churn"] == "Yes").astype(int)

    total_customers = len(df)
    churned = int(df["is_churn"].sum())
    total_monthly_rev = df["MonthlyCharges"].sum()
    lost_monthly_rev = df.loc[df["Churn"] == "Yes", "MonthlyCharges"].sum()

    metrics = {}

    # ---- headline KPIs --------------------------------------------------
    metrics["kpi"] = {
        "total_customers": total_customers,
        "churned_customers": churned,
        "active_customers": total_customers - churned,
        "churn_rate_pct": round(100 * churned / total_customers, 2),
        "total_monthly_revenue": round(total_monthly_rev, 2),
        "monthly_revenue_lost": round(lost_monthly_rev, 2),
        "annualized_revenue_lost": round(lost_monthly_rev * 12, 2),
        "pct_revenue_at_risk": round(100 * lost_monthly_rev / total_monthly_rev, 2),
        "avg_tenure_months": round(df["tenure"].mean(), 1),
        "avg_monthly_charges": round(df["MonthlyCharges"].mean(), 2),
    }

    def churn_by(col, label_map=None, min_n=1):
        g = df.groupby(col, observed=True).agg(
            total_customers=("Churn", "size"),
            churned_customers=("is_churn", "sum")).reset_index()
        g["churn_rate"] = (100 * g["churned_customers"] / g["total_customers"]).round(2)
        g = g[g["total_customers"] >= min_n].sort_values("churn_rate", ascending=False)
        if label_map:
            g[col] = g[col].map(label_map).fillna(g[col])
        return g

    # ---- 1. overall split ------------------------------------------------
    overall = df["Churn"].value_counts().rename_axis("Churn").reset_index(name="customers")
    overall["percentage"] = (100 * overall["customers"] / total_customers).round(2)
    metrics["overall"] = overall.to_dict("records")

    # ---- 2. by contract ---------------------------------------------------
    by_contract = churn_by("Contract")
    metrics["by_contract"] = by_contract.to_dict("records")
    hbar(by_contract.set_index("Contract")["churn_rate"],
         "Churn Rate by Contract Type", "chart_by_contract.png", highlight_max=True)

    # ---- 3. by monthly-charge band -----------------------------------------
    df["charge_band"] = pd.cut(
        df["MonthlyCharges"], bins=[0, 40, 80, 1000],
        labels=["Low (<$40)", "Medium ($40-$80)", "High (>$80)"])
    by_charge = churn_by("charge_band")
    metrics["by_charge_band"] = by_charge.to_dict("records")
    hbar(by_charge.set_index("charge_band")["churn_rate"],
         "Churn Rate by Monthly Charge Band", "chart_by_charges.png", highlight_max=True)

    # ---- 4. by tenure cohort ------------------------------------------------
    df["tenure_band"] = pd.cut(
        df["tenure"], bins=[-1, 11, 23, 47, 1000],
        labels=["0-11 mo (new)", "12-23 mo", "24-47 mo", "48+ mo (loyal)"])
    by_tenure = churn_by("tenure_band")
    metrics["by_tenure_band"] = by_tenure.to_dict("records")
    hbar(by_tenure.set_index("tenure_band")["churn_rate"],
         "Churn Rate by Tenure Cohort", "chart_by_tenure.png", highlight_max=True)

    # ---- 5. by payment method -----------------------------------------------
    by_payment = churn_by("PaymentMethod")
    metrics["by_payment_method"] = by_payment.to_dict("records")
    hbar(by_payment.set_index("PaymentMethod")["churn_rate"],
         "Churn Rate by Payment Method", "chart_by_payment.png", highlight_max=True)

    # ---- 6. by internet service -----------------------------------------------
    by_internet = churn_by("InternetService")
    by_internet["avg_monthly_charges"] = by_internet["InternetService"].map(
        df.groupby("InternetService")["MonthlyCharges"].mean().round(2))
    metrics["by_internet_service"] = by_internet.to_dict("records")
    hbar(by_internet.set_index("InternetService")["churn_rate"],
         "Churn Rate by Internet Service", "chart_by_internet.png", highlight_max=True)

    # ---- 7. by support add-ons (security / tech support) ----------------------
    has_internet = df[df["InternetService"] != "No"].copy()
    has_internet["support_combo"] = (
        "Security: " + has_internet["OnlineSecurity"] +
        " / Tech Support: " + has_internet["TechSupport"])
    g = has_internet.groupby("support_combo").agg(
        total_customers=("Churn", "size"), churned_customers=("is_churn", "sum")).reset_index()
    g["churn_rate"] = (100 * g["churned_customers"] / g["total_customers"]).round(2)
    g = g.sort_values("churn_rate", ascending=False)
    metrics["by_support"] = g.to_dict("records")
    hbar(g.set_index("support_combo")["churn_rate"],
         "Churn Rate by Support Add-ons", "chart_by_support.png", highlight_max=True)

    # ---- 8. by demographics (senior citizen) -----------------------------------
    df["age_group"] = df["SeniorCitizen"].map({1: "Senior", 0: "Non-senior"})
    by_senior = churn_by("age_group")
    metrics["by_senior"] = by_senior.to_dict("records")

    demo = df.groupby(["age_group", "Partner", "Dependents"]).agg(
        total_customers=("Churn", "size"), churned_customers=("is_churn", "sum")
    ).reset_index()
    demo["churn_rate"] = (100 * demo["churned_customers"] / demo["total_customers"]).round(2)
    metrics["by_demographics"] = demo.sort_values("churn_rate", ascending=False).to_dict("records")

    # ---- 9. revenue at risk by contract -----------------------------------------
    rev_risk = df.groupby("Contract").apply(
        lambda g: pd.Series({
            "monthly_revenue_lost": g.loc[g["Churn"] == "Yes", "MonthlyCharges"].sum(),
            "monthly_revenue_total": g["MonthlyCharges"].sum(),
        }), include_groups=False).reset_index()
    rev_risk["annualized_revenue_lost"] = (rev_risk["monthly_revenue_lost"] * 12).round(2)
    rev_risk = rev_risk.round(2).sort_values("monthly_revenue_lost", ascending=False)
    metrics["revenue_at_risk_by_contract"] = rev_risk.to_dict("records")
    hbar(rev_risk.set_index("Contract")["annualized_revenue_lost"],
         "Annualized Revenue Lost by Contract Type", "chart_revenue_at_risk.png",
         color=RED, fmt=usd)

    # ---- 10. high-risk segment ----------------------------------------------------
    hr_mask = ((df["Contract"] == "Month-to-month") & (df["tenure"] < 12) &
               (df["PaymentMethod"] == "Electronic check"))
    hr = df[hr_mask]
    metrics["high_risk_segment"] = {
        "definition": "Month-to-month contract + tenure < 12 months + Electronic check payment",
        "at_risk_customers": int(len(hr)),
        "churn_rate_pct": round(100 * hr["is_churn"].mean(), 2) if len(hr) else 0,
        "monthly_revenue_exposed": round(hr["MonthlyCharges"].sum(), 2),
        "annualized_revenue_exposed": round(hr["MonthlyCharges"].sum() * 12, 2),
    }

    # ---- 11. top at-risk active customers (retention target list) -----------------
    at_risk_active = df[(df["Churn"] == "No") & (df["Contract"] == "Month-to-month")].copy()
    at_risk_active = at_risk_active.sort_values("MonthlyCharges", ascending=False).head(20)
    metrics["top_at_risk_customers"] = at_risk_active[[
        "customerID", "Contract", "tenure", "MonthlyCharges", "TotalCharges",
        "PaymentMethod", "InternetService", "OnlineSecurity", "TechSupport",
    ]].round(2).to_dict("records")

    # ---- 12. CLV proxy by churn status --------------------------------------------
    clv = df.groupby("Churn").agg(
        customers=("Churn", "size"),
        avg_tenure=("tenure", "mean"),
        avg_monthly_charges=("MonthlyCharges", "mean"),
        avg_total_charges=("TotalCharges", "mean")).round(2).reset_index()
    metrics["clv_by_churn"] = clv.to_dict("records")

    # ---- overall churn donut-style single bar --------------------------------------
    fig, ax = plt.subplots(figsize=(6, 3.6))
    vals = [total_customers - churned, churned]
    labels = ["Retained", "Churned"]
    colors = [BLUE, RED]
    bars = ax.bar(labels, vals, color=colors, width=0.5, zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + total_customers * 0.015,
                f"{v:,}\n({100*v/total_customers:.1f}%)", ha="center",
                color=INK2, fontsize=10)
    ax.set_title("Customer Base: Retained vs Churned", color=INK, fontsize=13,
                 fontweight="bold", loc="left", pad=12)
    ax.set_yticks([])
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.22)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "chart_overall_churn.png"), dpi=130)
    plt.close(fig)

    # ---- write metrics.json ------------------------------------------------------
    with open(os.path.join(REPORTS, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2, default=str)

    print("Charts written to assets/ :")
    for f in sorted(os.listdir(ASSETS)):
        if f.endswith(".png"):
            print("  -", f)
    print("Metrics written to reports/metrics.json")
    print(f"\nHeadline: {total_customers:,} customers, {churned:,} churned "
          f"({metrics['kpi']['churn_rate_pct']}%), "
          f"{usd(metrics['kpi']['monthly_revenue_lost'])}/mo revenue lost "
          f"({usd(metrics['kpi']['annualized_revenue_lost'])}/yr)")


if __name__ == "__main__":
    main()
