from datetime import datetime
import logging
from pathlib import Path
import subprocess
import sys
import time
import schedule


BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "reports"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "scheduler.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def run_nav_fetch():
    """Runs the live NAV fetch script on weekdays."""
    if datetime.now().weekday() > 4:
        logging.info("Weekend detected. Skipping NAV fetch.")
        return

    logging.info("Starting scheduled NAV fetch...")
    try:
        script_path = BASE_DIR / "scripts" / "live_nav_fetch.py"
        if not script_path.exists():
            logging.error(f"Script not found at {script_path}")
            return

        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            logging.info("NAV fetch completed successfully.")
            logging.debug(result.stdout)
        else:
            logging.error(f"Error during NAV fetch: {result.stderr}")
    except Exception as exc:
        logging.error(f"Scheduler encountered an exception: {exc}")


schedule.every().day.at("20:00").do(run_nav_fetch)


if __name__ == "__main__":
    print("Mutual Fund NAV Scheduler started.")
    print("Auto-fetching NAV data every weekday at 20:00 (8 PM).")
    print("Press Ctrl+C to exit.")

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        print("\nScheduler stopped manually.")
        logging.info("Scheduler stopped manually.")
