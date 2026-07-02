"""
One command to rebuild every artifact in the project from
data/telco_customer_churn.csv.

Order:
  1. generate_data.py   (only if the CSV is missing — keeps existing data)
  2. load_sqlite.py     -> churn.db
  3. analyze.py         -> reports/metrics.json + assets/*.png
  4. build_excel.py     -> excel/churn_analysis.xlsx
  5. build_dashboard.py -> dashboard/churn_dashboard.html
  6. build_notebook.py  -> notebooks/churn_analysis.ipynb

Run:  python3 scripts/run_all.py
"""

import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "telco_customer_churn.csv")


def run(name):
    print(f"\n=== {name} ===")
    runpy.run_path(os.path.join(HERE, name), run_name="__main__")


def main():
    if not os.path.exists(CSV):
        run("generate_data.py")
    else:
        print(f"Using existing {os.path.relpath(CSV, ROOT)} "
              f"(delete it to regenerate).")
    run("load_sqlite.py")
    run("analyze.py")
    run("build_excel.py")
    run("build_dashboard.py")
    run("build_notebook.py")
    print("\nAll artifacts rebuilt. Open dashboard/churn_dashboard.html to view.")
    print("Tip: run `jupyter nbconvert --to notebook --execute --inplace "
          "notebooks/churn_analysis.ipynb` to refresh notebook outputs.")


if __name__ == "__main__":
    sys.exit(main())
