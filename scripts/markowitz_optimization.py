import sqlite3
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.optimize as sco


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"
OUTPUT_DIR = BASE_DIR / "reports" / "charts"


def run_markowitz_optimization(seed: int = 42):
    """
    Computes the Efficient Frontier and Optimal Tangency Portfolio weights
    for 5 selected mutual funds using decimal daily returns.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Running Markowitz Portfolio Optimization...")

    funds = ["119551", "120503", "118632", "119092", "120841"]
    placeholders = ",".join(["?"] * len(funds))

    with sqlite3.connect(DB_PATH) as conn:
        query = f"SELECT amfi_code, date, daily_return_pct FROM fact_nav WHERE amfi_code IN ({placeholders})"
        df = pd.read_sql_query(query, conn, params=funds)

        names_query = f"SELECT amfi_code, scheme_name FROM dim_fund WHERE amfi_code IN ({placeholders})"
        names_df = pd.read_sql_query(names_query, conn, params=funds)
        name_map = dict(zip(names_df.amfi_code, names_df.scheme_name))

    if df.empty:
        print("No data found for the selected funds.")
        return

    returns = (
        df.pivot(index="date", columns="amfi_code", values="daily_return_pct")[funds]
        .dropna()
        / 100.0
    )

    mean_returns = returns.mean() * 252.0
    cov_matrix = returns.cov() * 252.0

    num_assets = len(funds)
    risk_free_rate = 0.065

    def portfolio_annualised_performance(weights):
        p_ret = float(np.sum(mean_returns * weights))
        p_std = float(np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights))))
        return p_std, p_ret

    def negative_sharpe_ratio(weights):
        p_std, p_ret = portfolio_annualised_performance(weights)
        return -(p_ret - risk_free_rate) / p_std if p_std > 0 else 0.0

    constraints = ({"type": "eq", "fun": lambda x: np.sum(x) - 1.0},)
    bounds = tuple((0.0, 1.0) for _ in range(num_assets))
    init_guess = num_assets * [1.0 / num_assets]

    opt_result = sco.minimize(
        negative_sharpe_ratio,
        init_guess,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    if not opt_result.success:
        print(f"Optimization failed: {opt_result.message}")
        return

    optimal_weights = opt_result.x
    opt_vol, opt_ret = portfolio_annualised_performance(optimal_weights)
    opt_sharpe = (opt_ret - risk_free_rate) / opt_vol

    print("\n=== Optimal Portfolio Allocation (Max Sharpe) ===")
    for i, fund in enumerate(funds):
        print(f"{name_map.get(fund, fund)}: {optimal_weights[i] * 100:.2f}%")

    print(f"\nExpected Annual Return: {opt_ret * 100:.2f}%")
    print(f"Annual Volatility (Risk): {opt_vol * 100:.2f}%")
    print(f"Sharpe Ratio: {opt_sharpe:.2f}")

    rng = np.random.default_rng(seed)
    num_portfolios = 5000
    results = np.zeros((3, num_portfolios))

    for i in range(num_portfolios):
        weights = rng.random(num_assets)
        weights /= np.sum(weights)
        p_vol, p_ret = portfolio_annualised_performance(weights)
        results[0, i] = p_vol * 100.0
        results[1, i] = p_ret * 100.0
        results[2, i] = (p_ret - risk_free_rate) / p_vol

    plt.figure(figsize=(10, 7))
    plt.scatter(results[0, :], results[1, :], c=results[2, :], cmap="YlGnBu", marker="o", s=10, alpha=0.35)
    plt.colorbar(label="Sharpe Ratio")
    plt.scatter(opt_vol * 100.0, opt_ret * 100.0, marker="*", color="r", s=450, label="Optimal Portfolio")
    plt.title("Efficient Frontier - Portfolio Optimization")
    plt.xlabel("Annualised Volatility (%)")
    plt.ylabel("Annualised Return (%)")
    plt.legend()
    plt.grid(True, alpha=0.25)
    plt.tight_layout()

    save_path = OUTPUT_DIR / "efficient_frontier.png"
    plt.savefig(save_path, dpi=300)
    plt.close()
    print(f"\nSaved Efficient Frontier chart to: {save_path}")


if __name__ == "__main__":
    run_markowitz_optimization()
