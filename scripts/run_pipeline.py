import subprocess
import sys
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent


def run_script(script_name: str):
    print(f"\n{'=' * 50}")
    print(f"Executing: {script_name}")
    print(f"{'=' * 50}")

    script_path = SCRIPTS_DIR / script_name
    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"Error running {script_name}:")
        print(result.stdout)
        print(result.stderr)
        sys.exit(1)
    else:
        print(result.stdout)
        print(f"Success: {script_name}\n")


if __name__ == "__main__":
    print("Starting Indian Mutual Fund Analytics Pipeline...")

    # 1. Clean raw datasets -> data/processed/
    run_script("etl_pipeline.py")

    # 2. Rebuild SQLite Star Schema -> data/db/mf_analytics.db
    run_script("load_to_sqlite.py")

    # 3. Compute Risk, Alpha/Beta, and Scorecard Metrics -> data/processed/
    run_script("compute_metrics.py")

    # 4. Generate Fund Recommendations
    run_script("recommender.py")

    print("\nAll scripts executed successfully! Database and processed files are ready.")
