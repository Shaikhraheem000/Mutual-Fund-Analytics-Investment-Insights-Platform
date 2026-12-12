import sqlite3
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine


BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_DIR = BASE_DIR / "data" / "db"
DB_PATH = DB_DIR / "mf_analytics.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def load_data():
    """Initialize SQLite star schema from sql/schema.sql and load all processed CSVs."""
    print("=== STARTING DATABASE LOADING PROCESS ===")
    DB_DIR.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        conn.commit()
    print(f"Initialized database schema at {DB_PATH}")

    # Build dim_date from union of NAV, transaction, and benchmark dates
    print("\nGenerating dim_date entries...")
    nav_df = pd.read_csv(PROCESSED_DIR / "02_nav_history.csv")
    tx_df = pd.read_csv(PROCESSED_DIR / "08_investor_transactions.csv")
    bm_df = pd.read_csv(PROCESSED_DIR / "10_benchmark_indices.csv")

    all_dates = pd.concat([
        pd.to_datetime(nav_df["date"]),
        pd.to_datetime(tx_df["transaction_date"]),
        pd.to_datetime(bm_df["date"]),
    ]).dropna().unique()

    all_dates = pd.Series(all_dates).sort_values()

    dim_date_df = pd.DataFrame({"date": all_dates.dt.strftime("%Y-%m-%d")})
    dim_date_df["year"] = all_dates.dt.year
    dim_date_df["month"] = all_dates.dt.month
    dim_date_df["quarter"] = all_dates.dt.quarter
    dim_date_df["day_of_week"] = all_dates.dt.dayofweek
    dim_date_df["is_weekday"] = (all_dates.dt.dayofweek < 5).astype(int)

    engine = create_engine(f"sqlite:///{DB_PATH}")
    print(f"\nLoading data into {DB_PATH}...")

    # Load dimensions first, then fact tables in FK order
    table_sources = [
        ("dim_fund", pd.read_csv(PROCESSED_DIR / "01_fund_master.csv")),
        ("dim_date", dim_date_df),
        ("fact_nav", nav_df),
        ("fact_transactions", tx_df),
        ("fact_performance", pd.read_csv(PROCESSED_DIR / "07_scheme_performance.csv")),
        ("fact_aum", pd.read_csv(PROCESSED_DIR / "03_aum_by_fund_house.csv")),
        ("fact_portfolio", pd.read_csv(PROCESSED_DIR / "09_portfolio_holdings.csv")),
        ("fact_sip_industry", pd.read_csv(PROCESSED_DIR / "04_monthly_sip_inflows.csv")),
        ("fact_category_inflows", pd.read_csv(PROCESSED_DIR / "05_category_inflows.csv")),
        ("fact_industry_folios", pd.read_csv(PROCESSED_DIR / "06_industry_folio_count.csv")),
        ("fact_benchmark_indices", bm_df),
    ]

    for table_name, df in table_sources:
        df.to_sql(table_name, engine, if_exists="append", index=False)
        print(f"-> Loaded {table_name}: {len(df)} rows")

    # Verify foreign key integrity
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_issues:
            raise RuntimeError(f"Foreign key violations detected: {fk_issues[:5]}")

    print("\n=== DATABASE LOADING & FOREIGN KEY VERIFICATION COMPLETE ===")


if __name__ == "__main__":
    load_data()
