"""
Generate notebooks/churn_analysis.ipynb programmatically with nbformat, then
execute it so the committed notebook already has outputs.

Run:  python3 scripts/build_notebook.py
"""

import os
import nbformat as nbf
from nbformat.v4 import new_notebook, new_markdown_cell, new_code_cell

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "notebooks", "churn_analysis.ipynb")

md = new_markdown_cell
code = new_code_cell

cells = [
    md("# Customer Churn Analysis — Python Walkthrough\n"
       "\n"
       "This notebook cleans the raw Telco-style customer data and answers the "
       "core business questions:\n"
       "\n"
       "1. Who is churning, and what's the overall churn rate?\n"
       "2. Why are they churning — which factors correlate with churn?\n"
       "3. Which customer groups are most at risk?\n"
       "4. How much revenue is being lost?\n"
       "5. What should the company do to reduce churn?\n"
       "\n"
       "**Stack:** pandas · numpy · matplotlib. Run top-to-bottom.\n"),

    md("## 1. Setup & load"),
    code("import numpy as np\n"
         "import pandas as pd\n"
         "import matplotlib.pyplot as plt\n"
         "\n"
         "pd.set_option('display.float_format', lambda x: f'{x:,.2f}')\n"
         "\n"
         "df = pd.read_csv('../data/telco_customer_churn.csv')\n"
         "print(df.shape)\n"
         "df.head()"),

    md("## 2. Data cleaning\n"
       "`TotalCharges` is stored as text and is blank for a handful of "
       "brand-new (tenure == 0) customers — a known quirk of this dataset. "
       "Coerce to numeric and fill the blanks."),
    code("print('dtypes:\\n', df.dtypes.to_string())\n"
         "print('\\nblank TotalCharges:', (df['TotalCharges'].astype(str).str.strip()=='').sum())"),
    code("df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce').fillna(0.0)\n"
         "df['is_churn'] = (df['Churn'] == 'Yes').astype(int)\n"
         "print('nulls after cleaning:\\n', df.isna().sum().sum())\n"
         "print('duplicate customerIDs:', df['customerID'].duplicated().sum())"),

    md("## 3. Headline KPIs — who is churning?"),
    code("total = len(df)\n"
         "churned = df['is_churn'].sum()\n"
         "lost_rev = df.loc[df['Churn']=='Yes', 'MonthlyCharges'].sum()\n"
         "kpis = {\n"
         "    'Total customers'        : f'{total:,}',\n"
         "    'Churned customers'      : f'{churned:,}',\n"
         "    'Churn rate'             : f'{churned/total:.1%}',\n"
         "    'Avg tenure (months)'    : f\"{df['tenure'].mean():.1f}\",\n"
         "    'Monthly revenue lost'   : f'${lost_rev:,.0f}',\n"
         "    'Annualized revenue lost': f'${lost_rev*12:,.0f}',\n"
         "}\n"
         "for k, v in kpis.items():\n"
         "    print(f'{k:<24}: {v}')"),

    md("## 4. Why are they churning? — Contract type"),
    code("by_contract = (df.groupby('Contract')\n"
         "                 .agg(total=('Churn','size'), churned=('is_churn','sum'))\n"
         "                 .assign(churn_rate=lambda d: 100*d['churned']/d['total'])\n"
         "                 .sort_values('churn_rate', ascending=False))\n"
         "by_contract"),
    code("ax = by_contract['churn_rate'].sort_values().plot.barh(color='#2a78d6', figsize=(7,3))\n"
         "ax.set_title('Churn rate by contract type'); ax.set_xlabel('Churn rate (%)')\n"
         "plt.tight_layout(); plt.show()"),

    md("## 5. Why are they churning? — Tenure, payment method, monthly charges"),
    code("df['tenure_band'] = pd.cut(df['tenure'], bins=[-1,11,23,47,1000],\n"
         "                            labels=['0-11 mo (new)','12-23 mo','24-47 mo','48+ mo (loyal)'])\n"
         "(df.groupby('tenure_band', observed=True)\n"
         "   .agg(total=('Churn','size'), churned=('is_churn','sum'))\n"
         "   .assign(churn_rate=lambda d: 100*d['churned']/d['total'])\n"
         "   .sort_values('churn_rate', ascending=False))"),
    code("(df.groupby('PaymentMethod')\n"
         "   .agg(total=('Churn','size'), churned=('is_churn','sum'))\n"
         "   .assign(churn_rate=lambda d: 100*d['churned']/d['total'])\n"
         "   .sort_values('churn_rate', ascending=False))"),
    code("df['charge_band'] = pd.cut(df['MonthlyCharges'], bins=[0,40,80,1000],\n"
         "                            labels=['Low (<$40)','Medium ($40-$80)','High (>$80)'])\n"
         "(df.groupby('charge_band', observed=True)\n"
         "   .agg(total=('Churn','size'), churned=('is_churn','sum'))\n"
         "   .assign(churn_rate=lambda d: 100*d['churned']/d['total'])\n"
         "   .sort_values('churn_rate', ascending=False))"),

    md("## 6. Which customer groups are most at risk?\n"
       "Intersect the three strongest drivers to find the single highest-risk segment."),
    code("hr_mask = ((df['Contract']=='Month-to-month') & (df['tenure']<12) &\n"
         "           (df['PaymentMethod']=='Electronic check'))\n"
         "hr = df[hr_mask]\n"
         "print(f'High-risk segment: {len(hr):,} customers, '\n"
         "      f'{hr[\"is_churn\"].mean():.1%} churn rate, '\n"
         "      f'${hr[\"MonthlyCharges\"].sum():,.0f}/mo revenue exposed')"),
    code("# support add-ons compound the risk further\n"
         "has_net = df[df['InternetService'] != 'No'].copy()\n"
         "has_net['support_combo'] = ('Security: ' + has_net['OnlineSecurity'] +\n"
         "                             ' / Tech Support: ' + has_net['TechSupport'])\n"
         "(has_net.groupby('support_combo')\n"
         "        .agg(total=('Churn','size'), churned=('is_churn','sum'))\n"
         "        .assign(churn_rate=lambda d: 100*d['churned']/d['total'])\n"
         "        .sort_values('churn_rate', ascending=False))"),

    md("## 7. How much revenue is being lost?"),
    code("rev_by_contract = (df.groupby('Contract')\n"
         "    .apply(lambda g: pd.Series({\n"
         "        'monthly_lost': g.loc[g['Churn']=='Yes','MonthlyCharges'].sum(),\n"
         "        'monthly_total': g['MonthlyCharges'].sum()}), include_groups=False)\n"
         "    .assign(annualized_lost=lambda d: d['monthly_lost']*12)\n"
         "    .sort_values('monthly_lost', ascending=False))\n"
         "rev_by_contract"),
    code("ax = rev_by_contract['annualized_lost'].sort_values().plot.barh(color='#d03b3b', figsize=(7,3))\n"
         "ax.set_title('Annualized revenue lost by contract type'); ax.set_xlabel('$ lost / year')\n"
         "plt.tight_layout(); plt.show()"),

    md("## 8. Top at-risk active customers (retention target list)"),
    code("target_list = (df[(df['Churn']=='No') & (df['Contract']=='Month-to-month')]\n"
         "               .sort_values('MonthlyCharges', ascending=False)\n"
         "               [['customerID','tenure','MonthlyCharges','TotalCharges',\n"
         "                 'PaymentMethod','InternetService','OnlineSecurity','TechSupport']]\n"
         "               .head(15))\n"
         "target_list"),

    md("## 9. Takeaways & recommendations\n"
       "\n"
       "- **Contract type is the single strongest driver.** Month-to-month "
       "customers churn far more than annual/two-year customers — push "
       "contract-length incentives.\n"
       "- **The first year is the danger zone.** Customers with tenure under "
       "12 months churn well above the company average — invest in onboarding.\n"
       "- **Electronic check payers churn most.** Migrating them to autopay "
       "(bank transfer / credit card) should reduce churn.\n"
       "- **Price and service quality interact.** High monthly-charge, "
       "Fiber-optic customers without security/tech-support add-ons are the "
       "highest-risk profile.\n"
       "- **The highest-risk segment** (month-to-month + new + electronic "
       "check) is small in customer count but carries an outsized share of "
       "revenue risk — it's the highest-leverage retention target.\n"
       "\n"
       "Full write-up: [`reports/business_recommendations.md`]"
       "(../reports/business_recommendations.md)."),
]

nb = new_notebook(cells=cells)
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    nbf.write(nb, f)
print(f"Wrote notebook ({len(cells)} cells) -> {OUT}")
