import sqlite3
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"
OUTPUT_DIR = BASE_DIR / "reports" / "charts"


def run_monte_carlo(amfi_code: str, days: int = 1260, simulations: int = 1000, seed: int = 42):
    """
    Runs a 5-year Monte Carlo Geometric Brownian Motion (GBM) simulation for a scheme.
    days = 1260 (252 trading days * 5 years).
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Running Monte Carlo Simulation for AMFI Code: {amfi_code}")

    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query(
            "SELECT date, nav, daily_return_pct FROM fact_nav WHERE amfi_code = ? ORDER BY date",
            conn,
            params=(str(amfi_code),),
        )

    if df.empty:
        print("No data found for this fund.")
        return

    returns = df["daily_return_pct"].dropna() / 100.0
    mu = returns.mean()
    vol = returns.std()
    last_nav = df["nav"].iloc[-1]

    print(f"Historical Mean Daily Return: {mu:.6f}, Daily Volatility: {vol:.6f}, Last NAV: {last_nav:.2f}")

    rng = np.random.default_rng(seed)
    simulated_navs = np.zeros((days, simulations))
    simulated_navs[0] = last_nav

    drift = mu - 0.5 * (vol ** 2)
    for t in range(1, days):
        z = rng.standard_normal(simulations)
        simulated_navs[t] = simulated_navs[t - 1] * np.exp(drift + vol * z)

    plt.figure(figsize=(12, 6))
    plt.plot(simulated_navs[:, :100], color="blue", alpha=0.05)

    percentiles = np.percentile(simulated_navs, [5, 50, 95], axis=1)
    plt.plot(percentiles[0], color="red", linewidth=2, label="5th Percentile (Worst Case)")
    plt.plot(percentiles[1], color="green", linewidth=2, label="50th Percentile (Median)")
    plt.plot(percentiles[2], color="orange", linewidth=2, label="95th Percentile (Best Case)")

    plt.title(f"Monte Carlo Simulation: 5-Year Projected NAV (Fund {amfi_code})")
    plt.xlabel("Trading Days")
    plt.ylabel("Projected NAV (INR)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    save_path = OUTPUT_DIR / f"monte_carlo_{amfi_code}.png"
    plt.savefig(save_path, dpi=300)
    plt.close()
    print(
        f"5Y Median Projected NAV: {percentiles[1, -1]:.2f} "
        f"(5th: {percentiles[0, -1]:.2f}, 95th: {percentiles[2, -1]:.2f})"
    )
    print(f"Saved Monte Carlo chart to: {save_path}")


if __name__ == "__main__":
    run_monte_carlo("119551")
