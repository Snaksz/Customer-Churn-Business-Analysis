"""
Load data/telco_customer_churn.csv into a SQLite database (churn.db) so the
queries in sql/churn_analysis_queries.sql can be executed directly.

Cleans the one known data-quality quirk in the Telco dataset: TotalCharges is
stored as text and is blank for a handful of brand-new (tenure == 0)
customers; those are coerced to numeric with the blanks -> NaN -> 0.

Run:  python3 scripts/load_sqlite.py
Then: sqlite3 churn.db < sql/churn_analysis_queries.sql
      (or open churn.db in DB Browser for SQLite)
"""

import os
import sqlite3
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "telco_customer_churn.csv")
DB = os.path.join(ROOT, "churn.db")


def main():
    df = pd.read_csv(CSV)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)

    con = sqlite3.connect(DB)
    df.to_sql("customers", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS idx_contract ON customers(Contract)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_churn    ON customers(Churn)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_payment  ON customers(PaymentMethod)")
    con.commit()

    n = con.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    con.close()
    print(f"Loaded {n:,} rows into {DB} (table: customers)")


if __name__ == "__main__":
    main()
