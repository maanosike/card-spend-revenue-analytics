"""Load raw CSVs into SQLite (sql/01_schema.sql) and run data-quality checks.

Run:  python src/build_database.py
"""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "card_analytics.db"
ORDER = ["plans", "merchant_categories", "companies", "cards", "transactions"]


def main() -> None:
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "01_schema.sql").read_text())
    for t in ORDER:
        df = pd.read_csv(ROOT / "data" / "raw" / f"{t}.csv")
        for col in ("is_foreign_currency", "is_fraud"):
            if col in df:
                df[col] = df[col].astype(int)
        df.to_sql(t, con, if_exists="append", index=False)
        print(f"loaded {t:<20} {len(df):>9,} rows")

    checks = {
        "transactions after churn": """
            SELECT COUNT(*) FROM transactions t JOIN companies c USING (company_id)
            WHERE c.churn_date IS NOT NULL AND t.txn_date > c.churn_date""",
        "transactions before signup": """
            SELECT COUNT(*) FROM transactions t JOIN companies c USING (company_id)
            WHERE t.txn_date < substr(c.signup_date, 1, 8) || '01'""",
        "cards belonging to wrong company": """
            SELECT COUNT(*) FROM transactions t JOIN cards k USING (card_id)
            WHERE t.company_id <> k.company_id""",
    }
    for name, q in checks.items():
        n = con.execute(q).fetchone()[0]
        assert n == 0, f"Data quality check failed: {name} ({n})"
        print(f"check ok: {name}")
    con.close()


if __name__ == "__main__":
    main()
