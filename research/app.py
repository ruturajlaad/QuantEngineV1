
from datetime import date

import altair as alt
import pandas as pd
import polars as pl
import streamlit as st

from config.settings import PRICES_FILE
from research.service import (
    DEFAULT_FACTOR_WEIGHTS,
    run_research_backtest,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Quant Engine V1",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

RED = "#E63946"
GOLD = "#F4C95D"
BLUE = "#277DA1"
SLATE = "#8A929E"
DARK = "#17191F"
GRID = "#30343B"


# =========================================================
# CUSTOM STYLING
# =========================================================

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {DARK};
    }}

    [data-testid="stSidebar"] {{
        background-color: #20232B;
        border-right: 1px solid #343842;
    }}

    .main-title {{
        font-size: 2.1rem;
        font-weight: 750;
        letter-spacing: -1px;
        color: #F5F5F5;
        margin-bottom: 0;
    }}

    .main-subtitle {{
        color: #9CA3AF;
        font-size: 0.9rem;
        margin-top: 4px;
    }}

    .section-label {{
        color: #A1A7B2;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
    }}

    .metric-card {{
        background: #222630;
        border: 1px solid #343A46;
        border-radius: 12px;
        padding: 17px 18px;
        min-height: 105px;
    }}

    .metric-label {{
        color: #9CA3AF;
        font-size: 0.78rem;
        margin-bottom: 9px;
    }}

    .metric-value {{
        color: #F5F5F5;
        font-size: 1.65rem;
        font-weight: 700;
    }}

    .metric-accent {{
        height: 3px;
        border-radius: 3px;
        margin-top: 12px;
    }}

    div[data-testid="stMetric"] {{
        background: #222630;
        border: 1px solid #343A46;
        border-radius: 12px;
        padding: 14px;
    }}

    div[data-testid="stMetricLabel"] {{
        color: #A1A7B2;
    }}

    div[data-testid="stTabs"] button {{
        font-size: 1rem;
        font-weight: 650;
    }}

    div[data-testid="stTabs"] button[aria-selected="true"] {{
        color: {RED};
        border-bottom-color: {RED};
    }}

    div[data-testid="stExpander"] {{
        border-color: #343A46;
        border-radius: 10px;
    }}

    .stButton > button[kind="primary"] {{
        background-color: {RED};
        border-color: {RED};
    }}

    .stButton > button[kind="primary"]:hover {{
        background-color: #C92F3C;
        border-color: #C92F3C;
    }}

    hr {{
        border-color: #343A46;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# HELPERS
# =========================================================

def to_pandas(df: pl.DataFrame) -> pd.DataFrame:
    return df.to_pandas()


def percentage(value):
    if value is None:
        return "N/A"
    return f"{value:.2%}"


def number(value):
    if value is None:
        return "N/A"
    return f"{value:,.2f}"


def metric_card(label, value, accent):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-accent"
                 style="background:{accent};"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chart_theme(chart):
    return (
        chart
        .configure_view(strokeOpacity=0)
        .configure_axis(
            labelColor="#B5BAC4",
            titleColor="#B5BAC4",
            gridColor=GRID,
            domainColor=GRID,
            tickColor=GRID,
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#D1D5DB",
            titleColor="#D1D5DB",
            orient="top",
        )
        .configure_title(
            color="#F5F5F5",
            fontSize=15,
            anchor="start",
        )
        .configure(background="transparent")
    )


def render_time_chart(
    df,
    title,
    y_title="Value",
    colors=None,
    area=False,
):
    """Render a multi-series time-series chart."""

    if df is None or df.is_empty():
        st.info("No data available.")
        return

    pdf = to_pandas(df)

    if "date" not in pdf.columns:
        st.warning(f"{title}: date column is unavailable.")
        return

    pdf["date"] = pd.to_datetime(pdf["date"])

    numeric_columns = pdf.select_dtypes(
        include="number"
    ).columns.tolist()

    if not numeric_columns:
        st.info("No numeric data available.")
        return

    long_df = pdf.melt(
        id_vars=["date"],
        value_vars=numeric_columns,
        var_name="series",
        value_name="value",
    ).dropna()

    if long_df.empty:
        st.info("No valid observations available.")
        return

    series_names = long_df["series"].unique().tolist()

    if colors is None:
        colors = []

        for name in series_names:
            lower = name.lower()

            if "benchmark" in lower or "nifty" in lower:
                colors.append(BLUE)
            elif "drawdown" in lower:
                colors.append(RED)
            elif "normalized" in lower:
                colors.append(GOLD)
            else:
                colors.append(RED)

    color_scale = alt.Scale(
        domain=series_names,
        range=colors[:len(series_names)],
    )

    base = alt.Chart(long_df).encode(
        x=alt.X(
            "date:T",
            title=None,
            axis=alt.Axis(format="%b %Y", tickCount=8),
        ),
        y=alt.Y(
            "value:Q",
            title=y_title,
            scale=alt.Scale(zero=False),
        ),
        color=alt.Color(
            "series:N",
            scale=color_scale,
            legend=alt.Legend(title=None),
        ),
        tooltip=[
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("series:N", title="Series"),
            alt.Tooltip("value:Q", format=".4f", title="Value"),
        ],
    )

    if area:
        chart = base.mark_area(
            opacity=0.28,
            line={"color": RED, "strokeWidth": 2},
        )
    else:
        chart = base.mark_line(
            strokeWidth=2.5,
        )

    st.altair_chart(
        chart_theme(chart.properties(
            title=title,
            height=330,
        )),
        width="stretch",
    )


def render_monthly_heatmap(df):

    if df is None or df.is_empty():
        st.info("Monthly returns unavailable.")
        return

    pdf = to_pandas(df)

    pdf["month"] = pdf["month"].map(
        lambda x: pd.Timestamp(2000, int(x), 1).strftime("%b")
    )

    heatmap = pdf.rename(
        columns={"monthly_return": "return"}
    )

    chart = alt.Chart(heatmap).mark_rect(
        cornerRadius=4,
        stroke="#20232B",
        strokeWidth=2,
    ).encode(
        x=alt.X(
            "month:O",
            sort=[
                "Jan", "Feb", "Mar", "Apr",
                "May", "Jun", "Jul", "Aug",
                "Sep", "Oct", "Nov", "Dec",
            ],
            title=None,
        ),
        y=alt.Y(
            "year:O",
            sort="descending",
            title=None,
        ),
        color=alt.Color(
            "return:Q",
            scale=alt.Scale(
                domain=[-0.15, 0, 0.15],
                range=[
                    "#E63946",  # Red: negative returns
                    "#F4C95D",  # Gold: neutral returns
                    "#2ECC71",  # Green: positive returns
                ],
                clamp=True,
            ),
            legend=alt.Legend(
                title="Monthly return",
                format=".0%",
            ),
        ),
        tooltip=[
            alt.Tooltip("year:O"),
            alt.Tooltip("month:O"),
            alt.Tooltip("return:Q", format=".2%"),
        ],
    )

    st.altair_chart(
        chart_theme(chart.properties(height=300)),
        width="stretch",
    )


# =========================================================
# SIDEBAR
# =========================================================

def render_sidebar():

    st.sidebar.markdown(
        f"""
        <div style="padding:10px 0 15px 0;">
            <div style="font-size:25px;font-weight:800;color:#F5F5F5;">
                <span style="color:{RED};">Q</span> QUANT ENGINE
            </div>
            <div style="font-size:11px;color:#9299A5;letter-spacing:2px;">
                RESEARCH TERMINAL · V1.0
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.divider()

    st.sidebar.subheader("Portfolio")

    top_n = st.sidebar.number_input(
        "Number of Holdings",
        min_value=1,
        max_value=100,
        value=20,
    )

    initial_capital = st.sidebar.number_input(
        "Initial Capital (₹)",
        min_value=10000,
        max_value=100000000,
        value=1000000,
        step=100000,
    )

    frequency = st.sidebar.selectbox(
        "Rebalancing Frequency",
        ["daily", "weekly", "monthly", "quarterly"],
        index=2,
    )

    execution_delay = st.sidebar.number_input(
        "Execution Delay (Trading Days)",
        min_value=0,
        max_value=10,
        value=1,
    )

    st.sidebar.divider()
    st.sidebar.subheader("Backtest Period")

    prices = pl.read_parquet(PRICES_FILE)

    available_start = prices["date"].min()
    available_end = prices["date"].max()

    start_date = st.sidebar.date_input(
        "Start Date",
        value=max(date(2020, 1, 1), available_start),
        min_value=available_start,
        max_value=available_end,
    )

    end_date = st.sidebar.date_input(
        "End Date",
        value=available_end,
        min_value=available_start,
        max_value=available_end,
    )

    st.sidebar.divider()
    st.sidebar.subheader("Factor Allocation")

    st.sidebar.caption(
        "Allocate 100% across your selected factors."
    )

    momentum = st.sidebar.slider(
        "Momentum",
        min_value=5,
        max_value=100,
        value=50,
        step=5,
        format="%d%%",
    )

    volatility = st.sidebar.slider(
        "Volatility",
        min_value=0,
        max_value=100,
        value=30,
        step=5,
        format="%d%%",
    )

    trend = st.sidebar.slider(
        "Trend",
        min_value=0,
        max_value=100,
        value=20,
        step=5,
        format="%d%%",
    )

    total = momentum + volatility + trend

    st.sidebar.metric(
        "Total Allocation",
        f"{total}%",
    )

    valid = total == 100

    if not valid:
        st.sidebar.warning(
            f"Remaining allocation: {100 - total}%"
            if total < 100
            else f"Allocation exceeds 100% by {total - 100}%"
        )

    st.sidebar.caption(
        "Momentum must remain positive in V1 because it "
        "is currently required for portfolio eligibility."
    )

    run_button = st.sidebar.button(
        "Run Backtest",
        type="primary",
        use_container_width=True,
        disabled=not valid or start_date >= end_date,
    )

    config = {
        "start_date": start_date,
        "end_date": end_date,
        "initial_capital": float(initial_capital),
        "top_n": int(top_n),
        "rebalance_frequency": frequency,
        "execution_delay": int(execution_delay),
        "factor_weights": {
            "momentum_12_1": momentum / 100,
            "volatility_252": volatility / 100,
            "price_to_sma_200": trend / 100,
        },
    }

    return config, run_button


# =========================================================
# HEADER
# =========================================================

st.markdown(
    """
    <div class="main-title">Quantitative Research Dashboard</div>
    <div class="main-subtitle">
        Factor-based portfolio construction, backtesting
        and performance intelligence.
    </div>
    """,
    unsafe_allow_html=True,
)

config, run_button = render_sidebar()


# =========================================================
# RUN BACKTEST
# =========================================================

if run_button:

    try:
        with st.spinner(
            "Calculating factors and executing portfolio simulation..."
        ):

            output = run_research_backtest(
                start_date=config["start_date"],
                end_date=config["end_date"],
                initial_capital=config["initial_capital"],
                top_n=config["top_n"],
                rebalance_frequency=config["rebalance_frequency"],
                execution_delay=config["execution_delay"],
                factor_weights=config["factor_weights"],
            )

            st.session_state["research_output"] = output
            st.session_state["research_config"] = config

        st.success("Backtest completed successfully.")

    except Exception as exc:
        st.error(f"Backtest failed: {exc}")
        st.exception(exc)


# =========================================================
# DASHBOARD CONTENT
# =========================================================

if "research_output" not in st.session_state:

    st.info(
        "Configure your strategy in the sidebar and run your first backtest."
    )

    st.markdown("### Platform capabilities")

    col1, col2, col3 = st.columns(3)

    col1.markdown("**Factor Research**")
    col1.caption("Momentum, risk and trend scoring.")

    col2.markdown("**Portfolio Construction**")
    col2.caption("Top-N selection and equal-weight portfolios.")

    col3.markdown("**Performance Intelligence**")
    col3.caption("Historical returns, benchmark and risk analytics.")

else:

    output = st.session_state["research_output"]

    result = output["result"]
    analyzer = output["analyzer"]
    datasets = output["datasets"]
    saved_config = st.session_state["research_config"]

    metrics = analyzer.summary()
    benchmark_metrics = analyzer.benchmark_summary()

    # -----------------------------------------------------
    # TOP SUMMARY
    # -----------------------------------------------------

    st.divider()

    st.markdown(
        f"""
        <div class="section-label">ACTIVE STRATEGY</div>
        <h3 style="margin-top:5px;">
            Top {saved_config['top_n']} ·
            {saved_config['rebalance_frequency'].capitalize()} Rebalancing
        </h3>
        <div style="color:#9299A5;font-size:13px;">
            {saved_config['start_date']} — {saved_config['end_date']}
            &nbsp; | &nbsp; NIFTY 50 Benchmark
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    tabs = st.tabs([
        "📈  Performance Overview",
        "💼  Portfolio Analytics",
    ])

    # =====================================================
    # TAB 1: PERFORMANCE OVERVIEW
    # =====================================================

    with tabs[0]:

        st.markdown("### Performance Summary")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            metric_card(
                "TOTAL RETURN",
                percentage(metrics.get("total_return")),
                RED,
            )

        with c2:
            metric_card(
                "CAGR",
                percentage(metrics.get("cagr")),
                GOLD,
            )

        with c3:
            metric_card(
                "SHARPE RATIO",
                number(metrics.get("sharpe_ratio")),
                BLUE,
            )

        with c4:
            metric_card(
                "MAX DRAWDOWN",
                percentage(metrics.get("maximum_drawdown")),
                RED,
            )

        st.write("")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Annualized Volatility",
            percentage(metrics.get("annualized_volatility")),
        )

        c2.metric(
            "Calmar Ratio",
            number(metrics.get("calmar_ratio")),
        )

        c3.metric(
            "Best Day",
            percentage(metrics.get("best_day")),
        )

        c4.metric(
            "Worst Day",
            percentage(metrics.get("worst_day")),
        )

        st.divider()

        st.markdown("### Growth of ₹1 Invested")

        render_time_chart(
            datasets.normalized_equity_curve(),
            "Strategy Growth",
            y_title="Growth multiple",
            colors=[GOLD],
        )

        st.divider()

        st.markdown("### Strategy vs NIFTY 50")

        render_time_chart(
            datasets.strategy_vs_benchmark(),
            "Relative Performance",
            y_title="Normalized value",
            colors=[RED, BLUE, GOLD, SLATE],
        )

        st.divider()

        st.markdown("### Drawdown Analysis")

        render_time_chart(
            datasets.drawdown_series(),
            "Portfolio Drawdown",
            y_title="Drawdown",
            colors=[RED],
            area=True,
        )

        st.divider()

        st.markdown("### Monthly Returns")

        render_monthly_heatmap(
            datasets.monthly_returns()
        )

        st.divider()

        st.markdown("### Benchmark Comparison")

        b1, b2, b3, b4 = st.columns(4)

        b1.metric(
            "NIFTY 50 Return",
            percentage(benchmark_metrics.get("total_return")),
        )

        b2.metric(
            "NIFTY 50 CAGR",
            percentage(benchmark_metrics.get("cagr")),
        )

        b3.metric(
            "NIFTY 50 Sharpe",
            number(benchmark_metrics.get("sharpe_ratio")),
        )

        b4.metric(
            "NIFTY 50 Max Drawdown",
            percentage(benchmark_metrics.get("maximum_drawdown")),
        )

        st.metric(
            "Strategy Excess CAGR",
            percentage(analyzer.excess_cagr()),
        )

    # =====================================================
    # TAB 2: PORTFOLIO ANALYTICS
    # =====================================================

    with tabs[1]:

        st.markdown("### Portfolio Snapshot")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Final Portfolio Value",
            f"₹{result.final_equity():,.2f}",
        )

        c2.metric(
            "Available Cash",
            f"₹{result.final_state.cash:,.2f}",
        )

        c3.metric(
            "Total Trades",
            f"{len(result.trades):,}",
        )

        st.divider()

        st.markdown("### Current Holdings")

        holdings = datasets.top_holdings(
            n=saved_config["top_n"]
        )

        if not holdings.is_empty():

            latest_date = holdings["date"].max()

            latest = (
                holdings
                .filter(pl.col("date") == latest_date)
                .sort("rank")
            )

            st.caption(f"Portfolio as of {latest_date}")

            st.dataframe(
                to_pandas(latest),
                use_container_width=True,
                hide_index=True,
            )

            if "weight" in latest.columns:

                weights = latest.select(
                    ["ticker", "weight"]
                ).sort("weight", descending=True)

                chart = alt.Chart(
                    to_pandas(weights)
                ).mark_bar(
                    cornerRadiusEnd=5,
                    color=RED,
                ).encode(
                    x=alt.X(
                        "weight:Q",
                        axis=alt.Axis(format="%"),
                        title="Portfolio weight",
                    ),
                    y=alt.Y(
                        "ticker:N",
                        sort="-x",
                        title=None,
                    ),
                    tooltip=[
                        "ticker",
                        alt.Tooltip("weight:Q", format=".2%"),
                    ],
                )

                st.altair_chart(
                    chart_theme(chart.properties(
                        title="Latest Portfolio Weights",
                        height=380,
                    )),
                    width="stretch",
                )

        else:
            st.info("No portfolio holdings available.")

        st.divider()

        st.markdown("### Portfolio Exposure Through Time")

        exposure = datasets.portfolio_exposure()

        if not exposure.is_empty():

            st.caption(
                "Historical security weights across the portfolio."
            )

            if {"date", "ticker", "weight"}.issubset(exposure.columns):

                exposure_pdf = to_pandas(exposure)
                exposure_pdf["date"] = pd.to_datetime(
                    exposure_pdf["date"]
                )

                latest_date = exposure_pdf["date"].max()

                top_tickers = (
                    exposure_pdf[
                        exposure_pdf["date"] == latest_date
                    ]
                    .nlargest(10, "weight")["ticker"]
                    .tolist()
                )

                exposure_pdf = exposure_pdf[
                    exposure_pdf["ticker"].isin(top_tickers)
                ]

                chart = alt.Chart(
                    exposure_pdf
                ).mark_line(
                    strokeWidth=2,
                ).encode(
                    x=alt.X("date:T", title=None),
                    y=alt.Y(
                        "weight:Q",
                        title="Portfolio weight",
                        axis=alt.Axis(format="%"),
                    ),
                    color=alt.Color(
                        "ticker:N",
                        scale=alt.Scale(
                            range=[
                                RED, GOLD, BLUE, "#8E6CBB",
                                "#55A630", "#F28F3B", "#5BC0BE",
                                "#E76F51", "#A8DADC", SLATE,
                            ]
                        ),
                    ),
                    tooltip=["date:T", "ticker:N", "weight:Q"],
                )

                st.altair_chart(
                    chart_theme(chart.properties(
                        title="Top 10 Holdings Over Time",
                        height=380,
                    )),
                    width="stretch",
                )

        else:
            st.info("Portfolio exposure is unavailable.")

        st.divider()

        st.markdown("### Portfolio Concentration")

        concentration = datasets.concentration()

        render_time_chart(
            concentration,
            "Herfindahl-Hirschman Index",
            y_title="HHI",
            colors=[GOLD],
        )

        st.caption(
            "HHI is calculated as the sum of squared portfolio weights. "
            "Higher values indicate greater concentration."
        )

        st.divider()

        st.markdown("### Factor Configuration")

        factor_data = pd.DataFrame({
            "Factor": [
                "Momentum (12-1)",
                "Volatility (252)",
                "Trend (Price / SMA 200)",
            ],
            "Weight": [
                saved_config["factor_weights"]["momentum_12_1"],
                saved_config["factor_weights"]["volatility_252"],
                saved_config["factor_weights"]["price_to_sma_200"],
            ],
        })

        factor_chart = alt.Chart(
            factor_data
        ).mark_bar(
            cornerRadiusEnd=6,
        ).encode(
            x=alt.X(
                "Weight:Q",
                axis=alt.Axis(format="%"),
                title="Factor allocation",
            ),
            y=alt.Y(
                "Factor:N",
                sort="-x",
                title=None,
            ),
            color=alt.Color(
                "Factor:N",
                scale=alt.Scale(
                    range=[RED, GOLD, BLUE]
                ),
                legend=None,
            ),
            tooltip=[
                "Factor:N",
                alt.Tooltip("Weight:Q", format=".0%"),
            ],
        )

        st.altair_chart(
            chart_theme(factor_chart.properties(
                height=180,
            )),
            width="stretch",
        )

    # -----------------------------------------------------
    # FOOTER
    # -----------------------------------------------------

    st.divider()

    st.caption(
        "QUANT ENGINE V1.0  ·  Historical simulation only. "
        "Past performance does not guarantee future results."
    )
