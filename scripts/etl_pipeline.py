from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def _strip_text_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Strip leading/trailing whitespace from specified string columns."""
    for col in columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    return df


def clean_fund_master() -> pd.DataFrame:
    print("Cleaning Fund Master...")
    df = pd.read_csv(RAW_DIR / "01_fund_master.csv")
    df = _strip_text_columns(
        df,
        [
            "fund_house",
            "scheme_name",
            "category",
            "sub_category",
            "plan",
            "benchmark",
            "fund_manager",
            "risk_category",
            "sebi_category_code",
        ],
    )
    df["launch_date"] = pd.to_datetime(df["launch_date"]).dt.strftime("%Y-%m-%d")
    df["expense_ratio_pct"] = pd.to_numeric(df["expense_ratio_pct"], errors="coerce").clip(0.1, 2.5)
    df.to_csv(PROCESSED_DIR / "01_fund_master.csv", index=False)
    print(f"-> Saved 01_fund_master.csv: {len(df)} rows")
    return df


def clean_nav_history() -> pd.DataFrame:
    print("Cleaning NAV History...")
    df = pd.read_csv(RAW_DIR / "02_nav_history.csv")
    df["date"] = pd.to_datetime(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["nav"])
    df = df[df["nav"] > 0]
    df = df.drop_duplicates(subset=["amfi_code", "date"]).sort_values(["amfi_code", "date"])

    # Expand to contiguous calendar days and forward-fill weekends/holidays per scheme
    filled_groups = []
    for amfi, group in df.groupby("amfi_code"):
        group = group.sort_values("date")
        full_idx = pd.date_range(group["date"].min(), group["date"].max(), freq="D", name="date")
        reindexed = group.set_index("date").reindex(full_idx)
        reindexed["amfi_code"] = amfi
        reindexed["nav"] = reindexed["nav"].ffill()
        filled_groups.append(reindexed.reset_index())

    df_clean = pd.concat(filled_groups, ignore_index=True)
    df_clean["date"] = df_clean["date"].dt.strftime("%Y-%m-%d")
    df_clean["daily_return_pct"] = (
        df_clean.groupby("amfi_code")["nav"].pct_change().fillna(0.0) * 100.0
    )

    df_clean.to_csv(PROCESSED_DIR / "02_nav_history.csv", index=False)
    print(f"-> Saved 02_nav_history.csv: {len(df_clean)} rows")
    return df_clean


def clean_investor_transactions() -> pd.DataFrame:
    print("Cleaning Investor Transactions...")
    df = pd.read_csv(RAW_DIR / "08_investor_transactions.csv")
    df["transaction_date"] = pd.to_datetime(df["transaction_date"]).dt.strftime("%Y-%m-%d")

    type_map = {
        "sip": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "redemption": "Redemption",
    }
    df["transaction_type"] = (
        df["transaction_type"]
        .astype(str)
        .str.strip()
        .map(lambda x: type_map.get(x.lower(), x.capitalize()))
    )

    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df = df[df["amount_inr"] > 0].copy()

    kyc_map = {"verified": "Verified", "pending": "Pending"}
    df["kyc_status"] = (
        df["kyc_status"]
        .astype(str)
        .str.strip()
        .map(lambda x: kyc_map.get(x.lower(), x.capitalize()))
    )

    df.to_csv(PROCESSED_DIR / "08_investor_transactions.csv", index=False)
    print(f"-> Saved 08_investor_transactions.csv: {len(df)} rows")
    return df


def clean_supporting_datasets():
    print("Cleaning Supporting Fact Datasets...")

    # 03: AUM by Fund House
    df_aum = pd.read_csv(RAW_DIR / "03_aum_by_fund_house.csv")
    df_aum["date"] = pd.to_datetime(df_aum["date"]).dt.strftime("%Y-%m-%d")
    df_aum = _strip_text_columns(df_aum, ["fund_house"])
    df_aum.to_csv(PROCESSED_DIR / "03_aum_by_fund_house.csv", index=False)
    print(f"-> Saved 03_aum_by_fund_house.csv: {len(df_aum)} rows")

    # 04: Monthly SIP Inflows
    df_sip = pd.read_csv(RAW_DIR / "04_monthly_sip_inflows.csv")
    df_sip = _strip_text_columns(df_sip, ["month"])
    df_sip.to_csv(PROCESSED_DIR / "04_monthly_sip_inflows.csv", index=False)
    print(f"-> Saved 04_monthly_sip_inflows.csv: {len(df_sip)} rows")

    # 05: Category Inflows
    df_cat = pd.read_csv(RAW_DIR / "05_category_inflows.csv")
    df_cat = _strip_text_columns(df_cat, ["month", "category"])
    df_cat.to_csv(PROCESSED_DIR / "05_category_inflows.csv", index=False)
    print(f"-> Saved 05_category_inflows.csv: {len(df_cat)} rows")

    # 06: Industry Folio Count
    df_folio = pd.read_csv(RAW_DIR / "06_industry_folio_count.csv")
    df_folio = _strip_text_columns(df_folio, ["month"])
    df_folio.to_csv(PROCESSED_DIR / "06_industry_folio_count.csv", index=False)
    print(f"-> Saved 06_industry_folio_count.csv: {len(df_folio)} rows")

    # 07: Scheme Performance
    df_sp = pd.read_csv(RAW_DIR / "07_scheme_performance.csv")
    num_cols = [
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "aum_crore",
        "expense_ratio_pct",
        "morningstar_rating",
    ]
    for col in num_cols:
        if col in df_sp.columns:
            df_sp[col] = pd.to_numeric(df_sp[col], errors="coerce")
    df_sp["expense_ratio_pct"] = df_sp["expense_ratio_pct"].clip(0.1, 2.5)
    df_sp.to_csv(PROCESSED_DIR / "07_scheme_performance.csv", index=False)
    print(f"-> Saved 07_scheme_performance.csv: {len(df_sp)} rows")

    # 09: Portfolio Holdings
    df_port = pd.read_csv(RAW_DIR / "09_portfolio_holdings.csv")
    df_port["portfolio_date"] = pd.to_datetime(df_port["portfolio_date"]).dt.strftime("%Y-%m-%d")
    df_port = _strip_text_columns(df_port, ["stock_symbol", "stock_name", "sector"])
    df_port.to_csv(PROCESSED_DIR / "09_portfolio_holdings.csv", index=False)
    print(f"-> Saved 09_portfolio_holdings.csv: {len(df_port)} rows")

    # 10: Benchmark Indices
    df_bm = pd.read_csv(RAW_DIR / "10_benchmark_indices.csv")
    df_bm["date"] = pd.to_datetime(df_bm["date"]).dt.strftime("%Y-%m-%d")
    df_bm = _strip_text_columns(df_bm, ["index_name"])
    df_bm = df_bm[df_bm["close_value"] > 0].sort_values(["index_name", "date"])
    df_bm.to_csv(PROCESSED_DIR / "10_benchmark_indices.csv", index=False)
    print(f"-> Saved 10_benchmark_indices.csv: {len(df_bm)} rows")


def run():
    print("Starting ETL Transform Pipeline...")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    clean_fund_master()
    clean_nav_history()
    clean_investor_transactions()
    clean_supporting_datasets()
    print("ETL Transform completed successfully! Processed CSVs saved to data/processed/.")


if __name__ == "__main__":
    run()
