"""
Build excel/churn_analysis.xlsx from data/telco_customer_churn.csv.

Creates a multi-tab workbook that mirrors what a BA would hand to management:

  * Executive Summary  - headline KPIs + written takeaways
  * Data               - the underlying customer records (as an Excel Table)
  * By Contract        - churn rate pivot + bar chart
  * By Tenure           - churn rate by tenure cohort + bar chart
  * By Payment Method   - churn rate pivot + bar chart
  * By Monthly Charges  - churn rate by charge band + bar chart
  * Revenue at Risk     - revenue lost by contract, live formulas
  * High-Risk Customers - retention target list (top at-risk active accounts)

Native Excel charts and formulas are used (not just pasted images) so the
workbook is interactive.

Run:  python3 scripts/build_excel.py
"""

import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, Reference
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "telco_customer_churn.csv")
OUT = os.path.join(ROOT, "excel", "churn_analysis.xlsx")

# palette (matches the dataviz reference instance)
NAVY = "1F3B57"
BLUE = "2A78D6"
RED = "D03B3B"
LIGHT = "DDEAF7"
LIGHTRED = "F8D0D0"
GREY = "F2F2F0"
WHITE = "FFFFFF"

H1 = Font(name="Calibri", size=18, bold=True, color=WHITE)
H2 = Font(name="Calibri", size=13, bold=True, color=NAVY)
HEADER = Font(name="Calibri", size=11, bold=True, color=WHITE)
BOLD = Font(bold=True)
thin = Side(style="thin", color="D0D0D0")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
MONEY = '#,##0'
MONEY2 = '$#,##0'
MONEY2D = '$#,##0.00'
PCT = '0.0%'
PCT1 = '0.0"%"'


def style_header_row(ws, row, ncols, start_col=1, fill=BLUE):
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = HEADER
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER


def write_df(ws, df, start_row=1, start_col=1, money_cols=(), pct_cols=(),
             int_cols=(), highlight_col=None, highlight_thresh=None):
    for j, col in enumerate(df.columns):
        ws.cell(row=start_row, column=start_col + j, value=str(col))
    style_header_row(ws, start_row, len(df.columns), start_col)
    for i, (_, rec) in enumerate(df.iterrows(), start=1):
        r = start_row + i
        row_flag = highlight_col and rec.get(highlight_col, 0) > (highlight_thresh or 0)
        for j, col in enumerate(df.columns):
            cell = ws.cell(row=r, column=start_col + j, value=rec[col])
            cell.border = BORDER
            if col in money_cols:
                cell.number_format = MONEY2
            elif col in pct_cols:
                cell.number_format = PCT1
            elif col in int_cols:
                cell.number_format = MONEY
            if row_flag:
                cell.fill = PatternFill("solid", fgColor=LIGHTRED)
            elif r % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=GREY)
    return start_row + len(df), start_col + len(df.columns) - 1


def autosize(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def main():
    df = pd.read_csv(CSV)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)
    df["is_churn"] = (df["Churn"] == "Yes").astype(int)
    total_customers = len(df)
    churned = int(df["is_churn"].sum())
    total_rev = df["MonthlyCharges"].sum()
    lost_rev = df.loc[df["Churn"] == "Yes", "MonthlyCharges"].sum()

    wb = Workbook()

    # ==================================================================
    # 1. Executive Summary
    # ==================================================================
    ws = wb.active
    ws.title = "Executive Summary"
    ws.sheet_view.showGridLines = False
    ws.merge_cells("B2:G2")
    ws["B2"] = "Customer Churn - Executive Summary"
    ws["B2"].font = H1
    ws["B2"].fill = PatternFill("solid", fgColor=NAVY)
    ws["B2"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 34
    ws.merge_cells("B3:G3")
    ws["B3"] = (f"{total_customers:,} customers  |  generated from "
                f"telco_customer_churn.csv (synthetic, Telco-style)")
    ws["B3"].font = Font(italic=True, color="666666")

    kpis = [
        ("Churn Rate", churned / total_customers, PCT),
        ("Total Customers", total_customers, MONEY),
        ("Churned Customers", churned, MONEY),
        ("Monthly Revenue Lost", lost_rev, MONEY2),
        ("Annualized Revenue Lost", lost_rev * 12, MONEY2),
        ("Avg Tenure (months)", df["tenure"].mean(), '0.0'),
    ]
    col = 2
    for label, val, fmt in kpis:
        ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + 1)
        ws.merge_cells(start_row=6, start_column=col, end_row=7, end_column=col + 1)
        lc = ws.cell(row=5, column=col, value=label)
        lc.font = Font(bold=True, color=WHITE, size=10)
        lc.fill = PatternFill("solid", fgColor=BLUE if "Lost" not in label else RED)
        lc.alignment = Alignment(horizontal="center")
        vc = ws.cell(row=6, column=col, value=val)
        vc.number_format = fmt
        vc.font = Font(bold=True, size=16, color=NAVY)
        vc.fill = PatternFill("solid", fgColor=LIGHT)
        vc.alignment = Alignment(horizontal="center", vertical="center")
        col += 2

    ws["B9"] = "Key Findings"
    ws["B9"].font = H2
    by_contract = df.groupby("Contract")["is_churn"].mean().sort_values(ascending=False)
    by_payment = df.groupby("PaymentMethod")["is_churn"].mean().sort_values(ascending=False)
    new_cust = df[df["tenure"] < 12]
    new_churn = new_cust["is_churn"].mean()
    hr_mask = ((df["Contract"] == "Month-to-month") & (df["tenure"] < 12) &
               (df["PaymentMethod"] == "Electronic check"))
    findings = [
        f"1. {by_contract.index[0]} customers churn at {by_contract.iloc[0]:.1%} - "
        f"by far the highest of any contract type (vs {by_contract.iloc[-1]:.1%} for "
        f"{by_contract.index[-1]}).",
        f"2. New customers (tenure < 12 months) churn at {new_churn:.1%}, well above "
        f"the {churned/total_customers:.1%} company average - the first year is the "
        f"highest-risk window.",
        f"3. {by_payment.index[0]} payers churn at {by_payment.iloc[0]:.1%}, the "
        f"highest of any payment method - far above autopay methods.",
        f"4. Customers with high monthly charges churn more than low-charge customers "
        f"- price pressure is a real driver, concentrated in Fiber optic internet.",
        f"5. The intersection segment (month-to-month + new + electronic check) is "
        f"{hr_mask.sum():,} customers churning at {df[hr_mask]['is_churn'].mean():.1%} "
        f"- the single highest-risk group to target.",
    ]
    for i, f in enumerate(findings):
        c = ws.cell(row=10 + i, column=2, value=f)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=10 + i, start_column=2, end_row=10 + i, end_column=7)
        ws.row_dimensions[10 + i].height = 30

    ws["B16"] = "Recommendations (see reports/business_recommendations.md)"
    ws["B16"].font = H2
    recs = [
        "Offer discounts / incentives to move high-risk month-to-month customers to annual contracts.",
        "Build a 3-month onboarding/support program targeting the first-year churn spike.",
        "Push autopay (bank transfer / credit card) adoption to displace electronic check.",
        "Introduce loyalty perks at the 6- and 12-month marks to bridge customers past the danger zone.",
        "Review Fiber optic pricing and bundle free security/tech-support add-ons to reduce price-driven churn.",
    ]
    for i, r in enumerate(recs):
        ws.cell(row=17 + i, column=2, value=f"- {r}")
        ws.merge_cells(start_row=17 + i, start_column=2, end_row=17 + i, end_column=7)
    autosize(ws, {"A": 2, "B": 18, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14})

    # ==================================================================
    # 2. Data (Excel Table)
    # ==================================================================
    wd = wb.create_sheet("Data")
    cols = ["customerID", "gender", "SeniorCitizen", "Partner", "Dependents",
            "tenure", "Contract", "PaymentMethod", "InternetService",
            "OnlineSecurity", "TechSupport", "MonthlyCharges", "TotalCharges",
            "Churn"]
    data = df[cols].copy()
    for r in dataframe_to_rows(data, index=False, header=True):
        wd.append(r)
    ref = f"A1:{get_column_letter(len(cols))}{len(data)+1}"
    tbl = Table(displayName="ChurnData", ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    wd.add_table(tbl)
    for c in ("L", "M"):
        for cell in wd[c][1:]:
            cell.number_format = MONEY2D
    wd.freeze_panes = "A2"
    autosize(wd, {"A": 12, "B": 8, "C": 12, "D": 9, "E": 11, "F": 8, "G": 16,
                  "H": 24, "I": 14, "J": 14, "K": 12, "L": 14, "M": 12, "N": 8})

    # ==================================================================
    # 3. By Contract
    # ==================================================================
    wc = wb.create_sheet("By Contract")
    wc.sheet_view.showGridLines = False
    ct = df.groupby("Contract").agg(
        Total_Customers=("Churn", "size"), Churned=("is_churn", "sum")).reset_index()
    ct["Churn_Rate"] = ct["Churned"] / ct["Total_Customers"]
    ct = ct.sort_values("Churn_Rate", ascending=False)
    last_row, _ = write_df(wc, ct, int_cols=("Total_Customers", "Churned"),
                           pct_cols=("Churn_Rate",))
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Churn Rate by Contract Type"
    chart.height, chart.width = 8, 16
    dref = Reference(wc, min_col=4, min_row=1, max_row=last_row)
    cats = Reference(wc, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    wc.add_chart(chart, "F2")
    autosize(wc, {"A": 18, "B": 16, "C": 12, "D": 12})

    # ==================================================================
    # 4. By Tenure
    # ==================================================================
    wt = wb.create_sheet("By Tenure")
    wt.sheet_view.showGridLines = False
    df["tenure_band"] = pd.cut(df["tenure"], bins=[-1, 11, 23, 47, 1000],
                                labels=["0-11 mo (new)", "12-23 mo", "24-47 mo", "48+ mo (loyal)"])
    tb = df.groupby("tenure_band", observed=True).agg(
        Total_Customers=("Churn", "size"), Churned=("is_churn", "sum")).reset_index()
    tb["Churn_Rate"] = tb["Churned"] / tb["Total_Customers"]
    tb = tb.sort_values("Churn_Rate", ascending=False)
    tb.rename(columns={"tenure_band": "Tenure_Cohort"}, inplace=True)
    tb["Tenure_Cohort"] = tb["Tenure_Cohort"].astype(str)
    last_row, _ = write_df(wt, tb, int_cols=("Total_Customers", "Churned"),
                           pct_cols=("Churn_Rate",))
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Churn Rate by Tenure Cohort"
    chart.height, chart.width = 8, 16
    dref = Reference(wt, min_col=4, min_row=1, max_row=last_row)
    cats = Reference(wt, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    wt.add_chart(chart, "F2")
    autosize(wt, {"A": 18, "B": 16, "C": 12, "D": 12})

    # ==================================================================
    # 5. By Payment Method
    # ==================================================================
    wp = wb.create_sheet("By Payment Method")
    wp.sheet_view.showGridLines = False
    pm = df.groupby("PaymentMethod").agg(
        Total_Customers=("Churn", "size"), Churned=("is_churn", "sum")).reset_index()
    pm["Churn_Rate"] = pm["Churned"] / pm["Total_Customers"]
    pm = pm.sort_values("Churn_Rate", ascending=False)
    last_row, _ = write_df(wp, pm, int_cols=("Total_Customers", "Churned"),
                           pct_cols=("Churn_Rate",))
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Churn Rate by Payment Method"
    chart.height, chart.width = 9, 18
    dref = Reference(wp, min_col=4, min_row=1, max_row=last_row)
    cats = Reference(wp, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    wp.add_chart(chart, "F2")
    autosize(wp, {"A": 26, "B": 16, "C": 12, "D": 12})

    # ==================================================================
    # 6. By Monthly Charges
    # ==================================================================
    wm = wb.create_sheet("By Monthly Charges")
    wm.sheet_view.showGridLines = False
    df["charge_band"] = pd.cut(df["MonthlyCharges"], bins=[0, 40, 80, 1000],
                                labels=["Low (<$40)", "Medium ($40-$80)", "High (>$80)"])
    cb = df.groupby("charge_band", observed=True).agg(
        Total_Customers=("Churn", "size"), Churned=("is_churn", "sum")).reset_index()
    cb["Churn_Rate"] = cb["Churned"] / cb["Total_Customers"]
    cb = cb.sort_values("Churn_Rate", ascending=False)
    cb.rename(columns={"charge_band": "Charge_Band"}, inplace=True)
    cb["Charge_Band"] = cb["Charge_Band"].astype(str)
    last_row, _ = write_df(wm, cb, int_cols=("Total_Customers", "Churned"),
                           pct_cols=("Churn_Rate",))
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Churn Rate by Monthly Charge Band"
    chart.height, chart.width = 8, 16
    dref = Reference(wm, min_col=4, min_row=1, max_row=last_row)
    cats = Reference(wm, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    wm.add_chart(chart, "F2")
    autosize(wm, {"A": 18, "B": 16, "C": 12, "D": 12})

    # ==================================================================
    # 7. Revenue at Risk (live formulas)
    # ==================================================================
    wr = wb.create_sheet("Revenue at Risk")
    wr.sheet_view.showGridLines = False
    wr["A1"] = "Monthly revenue lost to churn, by contract type (live formula: =Lost/Total)"
    wr["A1"].font = H2
    headers = ["Contract", "Monthly Revenue (Total)", "Monthly Revenue Lost",
               "Annualized Revenue Lost", "% of Segment Revenue Lost"]
    for j, h in enumerate(headers, 1):
        wr.cell(row=3, column=j, value=h)
    style_header_row(wr, 3, len(headers))
    rr = df.groupby("Contract").apply(
        lambda g: pd.Series({
            "total": g["MonthlyCharges"].sum(),
            "lost": g.loc[g["Churn"] == "Yes", "MonthlyCharges"].sum(),
        }), include_groups=False).reset_index().sort_values("lost", ascending=False)
    for i, (_, rec) in enumerate(rr.iterrows(), start=4):
        wr.cell(row=i, column=1, value=rec["Contract"]).border = BORDER
        wr.cell(row=i, column=2, value=round(rec["total"], 2)).number_format = MONEY2
        wr.cell(row=i, column=3, value=round(rec["lost"], 2)).number_format = MONEY2
        wr.cell(row=i, column=4, value=f"=C{i}*12").number_format = MONEY2
        pcell = wr.cell(row=i, column=5, value=f"=C{i}/B{i}")
        pcell.number_format = PCT
        for c in range(1, 6):
            wr.cell(row=i, column=c).border = BORDER
        if rec["Contract"] == "Month-to-month":
            for c in range(1, 6):
                wr.cell(row=i, column=c).fill = PatternFill("solid", fgColor=LIGHTRED)
    tot = 3 + len(rr) + 1
    wr.cell(row=tot, column=1, value="TOTAL").font = BOLD
    wr.cell(row=tot, column=2, value=f"=SUM(B4:B{tot-1})").number_format = MONEY2
    wr.cell(row=tot, column=3, value=f"=SUM(C4:C{tot-1})").number_format = MONEY2
    wr.cell(row=tot, column=4, value=f"=C{tot}*12").number_format = MONEY2
    wr.cell(row=tot, column=5, value=f"=C{tot}/B{tot}").number_format = PCT
    for c in range(1, 6):
        wr.cell(row=tot, column=c).font = BOLD
    autosize(wr, {"A": 18, "B": 20, "C": 18, "D": 20, "E": 22})

    # ==================================================================
    # 8. High-Risk Customers (retention target list)
    # ==================================================================
    wh = wb.create_sheet("High-Risk Customers")
    wh.sheet_view.showGridLines = False
    wh["A1"] = ("Active month-to-month customers ranked by monthly charges "
                "(top retention targets)")
    wh["A1"].font = H2
    hr = df[(df["Churn"] == "No") & (df["Contract"] == "Month-to-month")].copy()
    hr = hr.sort_values("MonthlyCharges", ascending=False).head(30)
    hr_cols = ["customerID", "tenure", "MonthlyCharges", "TotalCharges",
               "PaymentMethod", "InternetService", "OnlineSecurity", "TechSupport"]
    hr_display = hr[hr_cols].reset_index(drop=True)
    write_df(wh, hr_display, start_row=3, money_cols=("MonthlyCharges", "TotalCharges"),
             int_cols=("tenure",),
             highlight_col=None)
    autosize(wh, {"A": 12, "B": 8, "C": 16, "D": 14, "E": 24, "F": 14, "G": 14, "H": 12})

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"Wrote workbook -> {OUT}")
    print("Sheets:", ", ".join(wb.sheetnames))


if __name__ == "__main__":
    main()
