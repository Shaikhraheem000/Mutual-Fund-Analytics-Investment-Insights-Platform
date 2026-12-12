from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html as html_lib
from pathlib import Path
import smtplib
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"
PREVIEW_PATH = BASE_DIR / "reports" / "email_preview.html"


def generate_email_html() -> str:
    """Generates the HTML content for the weekly email report."""
    with sqlite3.connect(DB_PATH) as conn:
        query = """
        SELECT f.scheme_name, f.category, p.return_1yr_pct, p.sharpe_ratio
        FROM fact_performance p
        JOIN dim_fund f ON p.amfi_code = f.amfi_code
        ORDER BY p.sharpe_ratio DESC
        LIMIT 5
        """
        top_funds = pd.read_sql_query(query, conn)

    rows_html = ""
    for _, row in top_funds.iterrows():
        rows_html += f"""
            <tr>
              <td>{html_lib.escape(str(row['scheme_name']))}</td>
              <td>{html_lib.escape(str(row['category']))}</td>
              <td>{row['return_1yr_pct']:.2f}%</td>
              <td>{row['sharpe_ratio']:.2f}</td>
            </tr>
        """

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8" />
    <style>
      body {{ font-family: Arial, sans-serif; color: #333; }}
      .header {{ background-color: #1a56db; color: white; padding: 20px; text-align: center; }}
      .content {{ padding: 20px; }}
      table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
      th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
      th {{ background-color: #f2f2f2; color: #1a56db; }}
      .footer {{ text-align: center; font-size: 12px; color: #777; margin-top: 30px; }}
    </style>
  </head>
  <body>
    <div class="header">
      <h2>Indian MF Analytics - Weekly Performance Summary</h2>
    </div>
    <div class="content">
      <p>Hello Investor,</p>
      <p>Here is your automated weekly summary of the top performing mutual funds (Ranked by Sharpe Ratio):</p>
      <table>
        <tr>
          <th>Scheme Name</th>
          <th>Category</th>
          <th>1Y Return (%)</th>
          <th>Sharpe Ratio</th>
        </tr>
        {rows_html}
      </table>
      <p>Open your Mutual Fund Analytics Dashboard for detailed insights.</p>
    </div>
    <div class="footer">
      <p>Generated automatically by the MF Analytics ETL Pipeline on {timestamp}</p>
    </div>
  </body>
</html>
"""


def send_email(sender_email: str, sender_password: str, receiver_email: str):
    """Generates and saves the HTML preview, and sends email via SMTP if credentials are supplied."""
    html_content = generate_email_html()
    PREVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_PATH.write_text(html_content, encoding="utf-8")
    print(f"Saved HTML email preview to: {PREVIEW_PATH}")

    if not sender_email or not sender_password:
        print("Skipping SMTP send (No credentials provided). Preview saved locally.")
        return

    print(f"Sending email to {receiver_email}...")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Indian MF Analytics: Weekly Summary ({datetime.now().strftime('%b %d, %Y')})"
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg.attach(MIMEText(html_content, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print("Email sent successfully!")
    except Exception as exc:
        print(f"Failed to send email: {exc}")


if __name__ == "__main__":
    send_email(sender_email="", sender_password="", receiver_email="test@example.com")
