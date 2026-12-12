import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="Indian MF Analytics Dashboard", page_icon="📈", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "db" / "mf_analytics.db"


@st.cache_data
def load_data(query: str) -> pd.DataFrame:
    if not DB_PATH.exists():
        st.error(f"Database not found at {DB_PATH}. Run `python scripts/run_pipeline.py` first.")
        return pd.DataFrame()
    try:
        with sqlite3.connect(DB_PATH) as conn:
            return pd.read_sql_query(query, conn)
    except Exception as exc:
        st.error(f"Failed to query database: {exc}")
        return pd.DataFrame()


st.title("📈 Indian Mutual Fund Analytics Platform")
st.markdown("Interactive Mutual Fund Analytics & Recommendation Dashboard")
st.divider()

df_aum = load_data("SELECT * FROM fact_aum")
df_sip = load_data("SELECT month, sip_inflow_crore FROM fact_sip_industry ORDER BY month DESC LIMIT 1")
df_folios = load_data("SELECT month, total_folios_crore FROM fact_industry_folios ORDER BY month DESC LIMIT 1")
df_fund_count = load_data("SELECT COUNT(*) AS cnt FROM dim_fund")

df_perf = load_data(
    """
    SELECT
        f.amfi_code, f.scheme_name, f.fund_house, f.category, f.sub_category,
        f.risk_category, f.expense_ratio_pct,
        p.return_1yr_pct, p.return_3yr_pct, p.return_5yr_pct,
        p.sharpe_ratio, p.alpha, p.beta, p.max_drawdown_pct
    FROM fact_performance p
    JOIN dim_fund f ON p.amfi_code = f.amfi_code
    """
)

tab1, tab2, tab3 = st.tabs(["📊 Industry Overview", "💹 Fund Performance", "🤖 Fund Recommender"])

with tab1:
    st.header("Industry Overview")

    latest_aum_lakh_cr = (
        df_aum[df_aum["date"] == df_aum["date"].max()]["aum_lakh_crore"].sum()
        if not df_aum.empty
        else 0.0
    )
    latest_sip_cr = df_sip["sip_inflow_crore"].iloc[0] if not df_sip.empty else 0.0
    latest_folios_cr = df_folios["total_folios_crore"].iloc[0] if not df_folios.empty else 0.0
    total_schemes = int(df_fund_count["cnt"].iloc[0]) if not df_fund_count.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Top 10 AMCs AUM (Latest)", f"₹ {latest_aum_lakh_cr:,.2f} Lakh Cr")
    col2.metric("Latest Monthly SIP Inflow", f"₹ {latest_sip_cr:,.0f} Cr")
    col3.metric("Total Industry Folios", f"{latest_folios_cr:.2f} Cr")
    col4.metric("Tracked Schemes", f"{total_schemes:,}")

    st.divider()

    if not df_aum.empty:
        recent_aum = (
            df_aum[df_aum["date"] == df_aum["date"].max()]
            .sort_values("aum_crore", ascending=False)
            .head(10)
        )
        fig_aum = px.bar(
            recent_aum,
            x="fund_house",
            y="aum_crore",
            title="Top 10 AMCs by AUM (Latest Quarter)",
            labels={"aum_crore": "AUM (₹ Cr)", "fund_house": "Fund House"},
            color="aum_crore",
            color_continuous_scale="Blues",
        )
        st.plotly_chart(fig_aum, use_container_width=True)

with tab2:
    st.header("Fund Performance Metrics")

    if not df_perf.empty:
        sub_categories = ["All"] + sorted(df_perf["sub_category"].dropna().unique().tolist())
        selected_cat = st.selectbox("Filter by Sub-Category", sub_categories)

        filtered_df = (
            df_perf if selected_cat == "All" else df_perf[df_perf["sub_category"] == selected_cat]
        )

        fig_scatter = px.scatter(
            filtered_df,
            x="sharpe_ratio",
            y="return_3yr_pct",
            color="sub_category",
            hover_name="scheme_name",
            size="expense_ratio_pct",
            title="Risk (Sharpe) vs Reward (3Y Return) Bubble Chart",
            labels={
                "sharpe_ratio": "Sharpe Ratio (Risk-Adjusted Return)",
                "return_3yr_pct": "3Y CAGR (%)",
                "sub_category": "Sub-Category",
            },
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

        st.subheader("Fund Scorecard Table")
        st.dataframe(
            filtered_df[
                [
                    "scheme_name",
                    "sub_category",
                    "return_3yr_pct",
                    "sharpe_ratio",
                    "alpha",
                    "max_drawdown_pct",
                ]
            ].sort_values("sharpe_ratio", ascending=False),
            use_container_width=True,
        )

with tab3:
    st.header("🤖 Intelligent Fund Recommender")
    st.markdown("Filter funds by Risk Profile and rank by Sharpe Ratio.")

    if not df_perf.empty:
        risk_profile = st.radio("Select your risk appetite:", ["Low", "Moderate", "High"])

        risk_mapping = {
            "Low": ["Low", "Low to Moderate"],
            "Moderate": ["Moderate", "Moderately High"],
            "High": ["High", "Very High"],
        }
        allowed_risks = risk_mapping.get(risk_profile, [])
        recs = (
            df_perf[df_perf["risk_category"].isin(allowed_risks)]
            .sort_values("sharpe_ratio", ascending=False)
            .head(3)
        )

        if recs.empty:
            recs = df_perf.sort_values("sharpe_ratio", ascending=False).head(3)

        st.subheader(f"Top 3 Recommended Funds for {risk_profile} Risk:")

        for i, (_, row) in enumerate(recs.iterrows()):
            st.success(f"**{i + 1}. {row['scheme_name']}**")
            cols = st.columns(4)
            cols[0].metric("Sub-Category", row["sub_category"])
            cols[1].metric("3Y Return", f"{row['return_3yr_pct']:.2f}%")
            cols[2].metric("Sharpe Ratio", f"{row['sharpe_ratio']:.2f}")
            cols[3].metric("Max Drawdown", f"{row['max_drawdown_pct']:.2f}%")
