from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def recommend_funds(risk_appetite: str):
    """Print top 3 funds by Sharpe ratio matching the requested risk appetite."""
    print(f"\nGenerating Fund Recommendations for Risk Appetite: {risk_appetite.upper()}")

    scorecard_path = PROCESSED_DIR / "fund_scorecard.csv"
    fund_master_path = PROCESSED_DIR / "01_fund_master.csv"
    if not scorecard_path.exists() or not fund_master_path.exists():
        print("Required data files not found. Run ETL and compute_metrics first.")
        return

    scorecard = pd.read_csv(scorecard_path)
    fund_master = pd.read_csv(fund_master_path)

    merged = pd.merge(
        scorecard,
        fund_master[["amfi_code", "sub_category", "risk_category"]],
        on="amfi_code",
        how="inner",
    )

    risk_mapping = {
        "low": ["Low", "Low to Moderate"],
        "moderate": ["Moderate", "Moderately High"],
        "high": ["High", "Very High"],
    }

    target_risks = risk_mapping.get(risk_appetite.lower(), [])
    filtered = merged[merged["risk_category"].isin(target_risks)]

    if filtered.empty:
        print("No funds matched your criteria.")
        return

    top_3 = filtered.sort_values(by="sharpe_ratio", ascending=False).head(3)

    print("-" * 64)
    print(f"{'Fund Name':<35} | {'Sub-Category':<15} | {'Sharpe'}")
    print("-" * 64)
    for _, row in top_3.iterrows():
        print(
            f"{str(row['scheme_name'])[:34]:<35} | "
            f"{str(row['sub_category'])[:15]:<15} | "
            f"{row['sharpe_ratio']:.2f}"
        )
    print("-" * 64)


if __name__ == "__main__":
    recommend_funds("high")
    recommend_funds("moderate")
    recommend_funds("low")
