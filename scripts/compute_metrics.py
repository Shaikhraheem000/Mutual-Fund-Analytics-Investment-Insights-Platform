from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats


BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
RISK_FREE_RATE = 0.065  # 6.5% risk-free rate proxy


def compute_metrics():
    """Compute CAGR, risk ratios, OLS alpha/beta vs NIFTY100, drawdowns, and fund scorecard."""
    print("Computing Risk & Performance Metrics...")

    nav_path = PROCESSED_DIR / "02_nav_history.csv"
    fund_path = PROCESSED_DIR / "01_fund_master.csv"
    bm_path = PROCESSED_DIR / "10_benchmark_indices.csv"

    if not (nav_path.exists() and fund_path.exists() and bm_path.exists()):
        print("Required processed CSVs not found. Run ETL first.")
        return

    df_fund = pd.read_csv(fund_path)
    df_fund["amfi_code"] = df_fund["amfi_code"].astype(str)

    df_nav = pd.read_csv(nav_path)
    df_nav["amfi_code"] = df_nav["amfi_code"].astype(str)
    df_nav["date"] = pd.to_datetime(df_nav["date"])
    df_nav = df_nav.sort_values(["amfi_code", "date"])
    df_nav["daily_return"] = df_nav.groupby("amfi_code")["nav"].pct_change()

    df_bm = pd.read_csv(bm_path)
    df_bm["date"] = pd.to_datetime(df_bm["date"])
    nifty100 = df_bm[df_bm["index_name"] == "NIFTY100"].sort_values("date").copy()
    nifty100["bm_return"] = nifty100["close_value"].pct_change()

    fund_meta = df_fund.set_index("amfi_code").to_dict("index")

    perf_rows = []
    alpha_beta_rows = []

    for amfi, group in df_nav.groupby("amfi_code"):
        group = group.sort_values("date").copy()
        meta = fund_meta.get(amfi, {})
        scheme_name = meta.get("scheme_name", str(amfi))
        fund_house = meta.get("fund_house", "")
        category = meta.get("category", "")
        expense_ratio = meta.get("expense_ratio_pct", np.nan)

        start_date = group["date"].min()
        end_date = group["date"].max()
        nav_start = group["nav"].iloc[0]
        nav_end = group["nav"].iloc[-1]
        n_years = max((end_date - start_date).days / 365.25, 1e-6)

        # 1Y, 3Y, 5Y CAGR
        nav_1yr = group[group["date"] >= end_date - pd.Timedelta(days=365)]["nav"]
        cagr_1yr = ((nav_end / nav_1yr.iloc[0]) - 1.0) * 100.0 if len(nav_1yr) > 0 else np.nan

        nav_3yr = group[group["date"] >= end_date - pd.Timedelta(days=3 * 365)]["nav"]
        if len(nav_3yr) > 0:
            cagr_3yr = (((nav_end / nav_3yr.iloc[0]) ** (1.0 / 3.0)) - 1.0) * 100.0
        else:
            cagr_3yr = (((nav_end / nav_start) ** (1.0 / n_years)) - 1.0) * 100.0

        cagr_5yr = (((nav_end / nav_start) ** (1.0 / min(n_years, 5.0))) - 1.0) * 100.0

        # Annualized return, volatility, Sharpe, Sortino (252 trading days convention)
        returns = group["daily_return"].dropna()
        if len(returns) < 50:
            continue

        ann_return = returns.mean() * 252.0
        ann_std = returns.std() * np.sqrt(252.0)
        sharpe = (ann_return - RISK_FREE_RATE) / ann_std if ann_std > 0 else 0.0

        neg_returns = returns[returns < 0]
        downside_std = (
            np.sqrt(np.mean(neg_returns ** 2)) * np.sqrt(252.0)
            if len(neg_returns) > 0
            else 0.0
        )
        sortino = (ann_return - RISK_FREE_RATE) / downside_std if downside_std > 0 else 0.0

        # Max Drawdown + Peak/Trough dates
        group["cummax"] = group["nav"].cummax()
        group["drawdown"] = (group["nav"] / group["cummax"]) - 1.0
        trough_idx = group["drawdown"].idxmin()
        max_dd_pct = group.loc[trough_idx, "drawdown"] * 100.0
        trough_date = group.loc[trough_idx, "date"].strftime("%Y-%m-%d")
        peak_idx = group.loc[:trough_idx, "cummax"].idxmax()
        peak_date = group.loc[peak_idx, "date"].strftime("%Y-%m-%d")

        # OLS Alpha, Beta, R-squared, Tracking Error vs NIFTY100
        merged_bm = (
            group[["date", "daily_return"]]
            .merge(nifty100[["date", "bm_return"]], on="date")
            .dropna(subset=["daily_return", "bm_return"])
        )
        if len(merged_bm) > 50:
            slope, intercept, r_val, p_val, _ = stats.linregress(
                merged_bm["bm_return"], merged_bm["daily_return"]
            )
            beta = slope
            alpha = (intercept * 252.0) * 100.0
            r_squared = r_val ** 2
            tracking_error_pct = (
                (merged_bm["daily_return"] - merged_bm["bm_return"]).std()
                * np.sqrt(252.0)
                * 100.0
            )
        else:
            beta, alpha, r_squared, p_val, tracking_error_pct = 1.0, 0.0, 0.0, 1.0, np.nan

        alpha_beta_rows.append(
            {
                "amfi_code": amfi,
                "scheme_name": scheme_name,
                "category": category,
                "alpha": round(alpha, 2),
                "beta": round(beta, 2),
                "r_squared": round(r_squared, 4),
                "p_value": round(p_val, 6),
            }
        )

        perf_rows.append(
            {
                "amfi_code": amfi,
                "scheme_name": scheme_name,
                "fund_house": fund_house,
                "category": category,
                "expense_ratio_pct": expense_ratio,
                "return_1yr_pct": round(cagr_1yr, 2),
                "return_3yr_pct": round(cagr_3yr, 2),
                "return_5yr_pct": round(cagr_5yr, 2),
                "ann_return_pct": round(ann_return * 100.0, 2),
                "std_dev_ann_pct": round(ann_std * 100.0, 2),
                "sharpe_ratio": round(sharpe, 2),
                "sortino_ratio": round(sortino, 2),
                "alpha": round(alpha, 2),
                "beta": round(beta, 2),
                "max_drawdown_pct": round(max_dd_pct, 2),
                "peak_date": peak_date,
                "trough_date": trough_date,
                "tracking_error_pct": round(tracking_error_pct, 2)
                if pd.notna(tracking_error_pct)
                else np.nan,
                "r_squared": round(r_squared, 4),
            }
        )

    df_alpha_beta = pd.DataFrame(alpha_beta_rows).sort_values("alpha", ascending=False)
    df_alpha_beta.to_csv(PROCESSED_DIR / "alpha_beta.csv", index=False)

    df_master = pd.DataFrame(perf_rows)
    # Percentile Ranks where 100 = best
    df_master["rank_return_3yr"] = df_master["return_3yr_pct"].rank(ascending=True, pct=True) * 100.0
    df_master["rank_sharpe"] = df_master["sharpe_ratio"].rank(ascending=True, pct=True) * 100.0
    df_master["rank_alpha"] = df_master["alpha"].rank(ascending=True, pct=True) * 100.0
    df_master["rank_expense"] = df_master["expense_ratio_pct"].rank(ascending=False, pct=True) * 100.0
    df_master["rank_max_dd"] = df_master["max_drawdown_pct"].rank(ascending=True, pct=True) * 100.0

    df_master["composite_score"] = (
        0.30 * df_master["rank_return_3yr"]
        + 0.25 * df_master["rank_sharpe"]
        + 0.20 * df_master["rank_alpha"]
        + 0.15 * df_master["rank_expense"]
        + 0.10 * df_master["rank_max_dd"]
    ).round(2)

    df_scorecard = df_master.sort_values("composite_score", ascending=False).reset_index(drop=True)
    df_scorecard["scorecard_rank"] = df_scorecard.index + 1

    col_order = [
        "amfi_code",
        "scheme_name",
        "fund_house",
        "category",
        "expense_ratio_pct",
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "ann_return_pct",
        "std_dev_ann_pct",
        "sharpe_ratio",
        "sortino_ratio",
        "alpha",
        "beta",
        "max_drawdown_pct",
        "peak_date",
        "trough_date",
        "tracking_error_pct",
        "r_squared",
        "rank_return_3yr",
        "rank_sharpe",
        "rank_alpha",
        "rank_expense",
        "rank_max_dd",
        "composite_score",
        "scorecard_rank",
    ]
    df_scorecard = df_scorecard[col_order]
    df_scorecard.to_csv(PROCESSED_DIR / "fund_scorecard.csv", index=False)

    print("Saved alpha_beta.csv and fund_scorecard.csv to data/processed/.")


if __name__ == "__main__":
    compute_metrics()
