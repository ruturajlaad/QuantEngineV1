
import sys
from pathlib import Path
from datetime import date

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import altair as alt
import pandas as pd

import polars as pl
import streamlit as st
from research.comparison import (
    build_strategy_leaderboard,
    build_strategy_equity_comparison,
)
from config.settings import PRICES_FILE
from research.session import (
    initialize_session,
    get_strategies,
    create_strategy,
    update_strategy_config,
    rename_strategy,
    set_strategy_running,
    save_strategy_output,
    set_strategy_error,
    delete_strategy,
)

from research.service import run_research_backtest
from backtest.benchmark_loader import available_benchmarks
# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Quant Engine V1",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)
initialize_session()

RED = "#E05260"
GOLD = "#F2A900"
BLUE = "#48A9D6"
SLATE = "#8793A1"
DARK = "#0B0E11"
GRID = "#29323C"



# =========================================================
# BLOOMBERG-INSPIRED TERMINAL STYLING
# =========================================================

st.markdown(
    """
    <style>

    /* ================================================
       GLOBAL THEME
    ================================================ */

    :root {
        --terminal-bg: #0B0E11;
        --terminal-panel: #11161C;
        --terminal-panel-2: #171D24;
        --terminal-border: #29323C;
        --terminal-text: #E6EAF0;
        --terminal-muted: #8793A1;
        --terminal-amber: #F2A900;
        --terminal-green: #26C281;
        --terminal-red: #E05260;
        --terminal-blue: #48A9D6;
    }

    .stApp {
        background: var(--terminal-bg);
        color: var(--terminal-text);
        font-family: "Arial", "Helvetica Neue", sans-serif;
    }

    .main .block-container {
        max-width: 1600px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    /* ================================================
       SIDEBAR
    ================================================ */

    [data-testid="stSidebar"] {
        background: #0E1319;
        border-right: 1px solid var(--terminal-border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    [data-testid="stSidebar"] * {
        color: var(--terminal-text);
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: var(--terminal-amber);
        font-weight: 700;
        letter-spacing: 0.5px;
    }

    [data-testid="stSidebar"] hr {
        border-color: var(--terminal-border);
    }

    /* ================================================
       HEADER AND TYPOGRAPHY
    ================================================ */

    .main-title {
        font-size: 1.85rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        color: #F5F7FA;
        margin-bottom: 3px;
    }

    .main-subtitle {
        color: var(--terminal-muted);
        font-size: 0.78rem;
        letter-spacing: 1px;
        text-transform: uppercase;
        margin-top: 5px;
    }

    h1, h2, h3 {
        color: #E9EDF2 !important;
        letter-spacing: -0.2px;
    }

    h2 {
        font-size: 1.35rem !important;
    }

    h3 {
        font-size: 1.05rem !important;
        font-weight: 700 !important;
    }

    p, label, span {
        color: inherit;
    }

    .section-label {
        color: var(--terminal-amber);
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 1.8px;
        text-transform: uppercase;
    }

    /* ================================================
       METRIC CARDS
    ================================================ */

    .metric-card {
        background: var(--terminal-panel);
        border: 1px solid var(--terminal-border);
        border-radius: 5px;
        padding: 14px 16px;
        min-height: 100px;
    }

    .metric-label {
        color: var(--terminal-muted);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1px;
        margin-bottom: 10px;
        text-transform: uppercase;
    }

    .metric-value {
        color: #F4F6F8;
        font-size: 1.55rem;
        font-weight: 750;
        font-family: "Consolas", monospace;
    }

    .metric-accent {
        height: 2px;
        border-radius: 0;
        margin-top: 12px;
    }

    div[data-testid="stMetric"] {
        background: var(--terminal-panel);
        border: 1px solid var(--terminal-border);
        border-radius: 5px;
        padding: 12px 14px;
    }

    div[data-testid="stMetricLabel"] {
        color: var(--terminal-muted);
        font-size: 0.72rem;
        font-weight: 700;
    }

    div[data-testid="stMetricValue"] {
        color: #F5F7FA;
        font-family: "Consolas", monospace;
        font-weight: 700;
    }

    /* ================================================
       TABS
    ================================================ */

    div[data-testid="stTabs"] {
        border-bottom: 1px solid var(--terminal-border);
    }

    div[data-testid="stTabs"] button {
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.3px;
        color: var(--terminal-muted);
        padding: 12px 18px;
    }

    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: var(--terminal-amber);
        border-bottom: 2px solid var(--terminal-amber);
    }

    /* ================================================
       BUTTONS
    ================================================ */

    .stButton > button {
        background: var(--terminal-panel-2);
        color: var(--terminal-text);
        border: 1px solid var(--terminal-border);
        border-radius: 4px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.3px;
        transition: all 0.15s ease;
    }

    .stButton > button:hover {
        border-color: var(--terminal-amber);
        color: var(--terminal-amber);
        background: #202833;
    }

    .stButton > button[kind="primary"] {
        background: var(--terminal-amber);
        border-color: var(--terminal-amber);
        color: #11151A;
        font-weight: 800;
    }

    .stButton > button[kind="primary"]:hover {
        background: #FFC233;
        border-color: #FFC233;
        color: #11151A;
    }

    /* ================================================
       INPUTS AND SELECTBOXES
    ================================================ */

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div {
        background: #151B22;
        border-color: var(--terminal-border);
        border-radius: 4px;
    }

    div[data-baseweb="select"] span,
    div[data-baseweb="input"] input {
        color: var(--terminal-text);
    }

    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="input"] > div:focus-within {
        border-color: var(--terminal-amber);
    }

    /* ================================================
       DATAFRAMES
    ================================================ */

    div[data-testid="stDataFrame"] {
        border: 1px solid var(--terminal-border);
        border-radius: 5px;
        overflow: hidden;
    }

    [data-testid="stDataFrame"] [role="columnheader"] {
        background: #1B232C;
        color: var(--terminal-amber);
        font-size: 0.75rem;
        font-weight: 800;
    }

    /* ================================================
       CHARTS
    ================================================ */

    [data-testid="stVegaLiteChart"] {
        background: var(--terminal-panel);
        border: 1px solid var(--terminal-border);
        border-radius: 5px;
        padding: 8px;
    }

    /* ================================================
       EXPANDERS AND CONTAINERS
    ================================================ */

    div[data-testid="stExpander"] {
        background: var(--terminal-panel);
        border: 1px solid var(--terminal-border);
        border-radius: 5px;
    }

    div[data-testid="stAlert"] {
        border-radius: 4px;
    }

    /* ================================================
       DIVIDERS AND FOOTER
    ================================================ */

    hr {
        border-color: var(--terminal-border);
        margin-top: 1.2rem;
        margin-bottom: 1.2rem;
    }

    .stCaption {
        color: var(--terminal-muted);
    }

    /* ================================================
       SCROLLBAR
    ================================================ */

    ::-webkit-scrollbar {
        width: 7px;
        height: 7px;
    }

    ::-webkit-scrollbar-track {
        background: var(--terminal-bg);
    }

    ::-webkit-scrollbar-thumb {
        background: #39434F;
        border-radius: 5px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: var(--terminal-amber);
    }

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

def render_strategy_comparison():
    strategies = get_strategies()

    leaderboard = build_strategy_leaderboard(strategies)

    st.markdown("### Strategy Leaderboard")
    st.caption(
        "Performance and risk metrics across all successfully completed strategies."
    )

    if leaderboard.is_empty():
        st.info(
            "Run at least one successful backtest "
            "to see strategy performance."
        )
        return

    # -------------------------------------------------
    # LEADERBOARD
    # -------------------------------------------------

    display = (
        leaderboard
        .select([
            "strategy",
            "benchmark",
            "total_return",
            "cagr",
            "sharpe_ratio",
            "annualized_volatility",
            "maximum_drawdown",
            "calmar_ratio",
            "benchmark_cagr",
            "excess_cagr",
        ])
        .rename({
            "strategy": "Strategy",
            "benchmark": "Benchmark",
            "total_return": "Total Return",
            "cagr": "CAGR",
            "sharpe_ratio": "Sharpe Ratio",
            "annualized_volatility": "Annualized Volatility",
            "maximum_drawdown": "Max Drawdown",
            "calmar_ratio": "Calmar Ratio",
            "benchmark_cagr": "Benchmark CAGR",
            "excess_cagr": "Excess CAGR",
        })
        .with_columns([
            (pl.col("Total Return") * 100).round(2),
            (pl.col("CAGR") * 100).round(2),
            pl.col("Sharpe Ratio").round(2),
            (pl.col("Annualized Volatility") * 100).round(2),
            (pl.col("Max Drawdown") * 100).round(2),
            pl.col("Calmar Ratio").round(2),
            (pl.col("Benchmark CAGR") * 100).round(2),
            (pl.col("Excess CAGR") * 100).round(2),
        ])
    )

    st.dataframe(
        to_pandas(display),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Total Return": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "CAGR": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Sharpe Ratio": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Annualized Volatility": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Max Drawdown": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Calmar Ratio": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Benchmark CAGR": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Excess CAGR": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
        },
    )

    st.divider()

    # -------------------------------------------------
    # STRATEGY EQUITY COMPARISON
    # -------------------------------------------------

    st.markdown("### Relative Strategy Performance")

    st.caption(
        "Growth of ₹1 invested in each strategy, "
        "normalized to a common starting date."
    )

    equity_comparison = build_strategy_equity_comparison(
        strategies
    )

    if not equity_comparison.is_empty():

        comparison_colors = [
            GOLD,
            BLUE,
            "#26C281",
            RED,
            "#A78BFA",
        ]

        render_time_chart(
            equity_comparison,
            "Strategy Performance Comparison",
            y_title="Normalized portfolio value",
            colors=comparison_colors,
        )

    else:
        st.info(
            "At least two completed strategies with "
            "sufficient common historical dates are required "
            "for an equity comparison."
        )


    st.caption(
        "Strategies are ranked by CAGR. Excess CAGR is measured "
        "against each strategy's own selected benchmark."
    )

    st.divider()

    st.markdown("### Normalized Strategy Performance")

    equity_comparison = build_strategy_equity_comparison(
        strategies
    )

    if equity_comparison.is_empty():
        st.info(
            "At least two completed strategies with overlapping "
            "backtest dates are required for comparison."
        )
        return

    render_time_chart(
    equity_comparison,
    "Strategy Growth Comparison",
    y_title="Growth multiple (starting at 1.0)",
    colors=[
    "#F2A900",
    "#48A9D6",
    "#26C281",
    "#E05260",
    "#A78BFA",
    ],
)

# =========================================================
# SIDEBAR
# =========================================================

def create_and_select_strategy():
    strategy_id = create_strategy()

    st.session_state["active_strategy_selector"] = strategy_id
def render_sidebar():

    strategies = get_strategies()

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
    st.sidebar.subheader("Strategy Workspace")

    strategy_ids = list(strategies.keys())

    selected_strategy_id = st.session_state["selected_strategy_id"]

    selected_index = (
        strategy_ids.index(selected_strategy_id)
        if selected_strategy_id in strategy_ids
        else 0
    )

    selected_strategy_id = st.sidebar.selectbox(
        "Active Strategy",
        options=strategy_ids,
        index=selected_index,
        format_func=lambda sid: strategies[sid]["name"],
        key="active_strategy_selector",
    )

    st.session_state["selected_strategy_id"] = selected_strategy_id

    strategy = strategies[selected_strategy_id]

    col1, col2 = st.sidebar.columns(2)

    with col1:
        if st.button(
            "＋ New Strategy",
            use_container_width=True,
            disabled=len(strategies) >= 5,
            key="create_strategy_button",
        ):
            create_strategy()
            st.rerun()

    with col2:
        if st.button(
            "Delete",
            use_container_width=True,
            disabled=len(strategies) <= 1,
            key=f"delete_{selected_strategy_id}",
        ):
            delete_strategy(selected_strategy_id)
            st.rerun()

    strategy_name = st.sidebar.text_input(
        "Strategy Name",
        value=strategy["name"],
        key=f"strategy_name_{selected_strategy_id}",
    )

    if strategy_name.strip() and strategy_name != strategy["name"]:
        rename_strategy(selected_strategy_id, strategy_name)

    status = strategy["status"]

    status_labels = {
        "draft": "Draft",
        "running": "Running",
        "completed": "Completed",
        "failed": "Failed",
    }

    st.sidebar.caption(
        f"Status: {status_labels.get(status, status)}"
    )

    if strategy["error"]:
        st.sidebar.error(strategy["error"])

    st.sidebar.divider()

    # -----------------------------------------------------
    # LOAD STRATEGY-SPECIFIC CONFIGURATION
    # -----------------------------------------------------

    saved_config = strategy["config"]

    def setting(name, default):
        return saved_config.get(name, default)

    st.sidebar.subheader("Portfolio")

    top_n = st.sidebar.number_input(
        "Number of Holdings",
        min_value=1,
        max_value=100,
        value=int(setting("top_n", 20)),
        key=f"top_n_{selected_strategy_id}",
    )

    initial_capital = st.sidebar.number_input(
        "Initial Capital (₹)",
        min_value=10000,
        max_value=100000000,
        value=int(setting("initial_capital", 1000000)),
        step=100000,
        key=f"capital_{selected_strategy_id}",
    )

    frequency = st.sidebar.selectbox(
        "Rebalancing Frequency",
        ["daily", "weekly", "monthly", "quarterly"],
        index=["daily", "weekly", "monthly", "quarterly"].index(
            setting("rebalance_frequency", "monthly")
        ),
        key=f"frequency_{selected_strategy_id}",
    )

    execution_delay = st.sidebar.number_input(
        "Execution Delay (Trading Days)",
        min_value=0,
        max_value=10,
        value=int(setting("execution_delay", 1)),
        key=f"delay_{selected_strategy_id}",
    )

    # -----------------------------------------------------
    # BENCHMARK
    # -----------------------------------------------------

    st.sidebar.divider()
    st.sidebar.subheader("Benchmark")

    benchmark_options = available_benchmarks()

    benchmark_names = {
        item["id"]: item["name"]
        for item in benchmark_options
    }

    benchmark_ids = list(benchmark_names.keys())

    if not benchmark_ids:
        st.sidebar.error("No benchmark datasets available.")
        benchmark_id = None
    else:
        default_benchmark = setting("benchmark_id", "nifty50")

        if default_benchmark not in benchmark_ids:
            default_benchmark = (
                "nifty50" if "nifty50" in benchmark_ids
                else benchmark_ids[0]
            )

        benchmark_id = st.sidebar.selectbox(
            "Select Benchmark",
            options=benchmark_ids,
            index=benchmark_ids.index(default_benchmark),
            format_func=lambda value: benchmark_names[value],
            key=f"benchmark_{selected_strategy_id}",
        )

    # -----------------------------------------------------
    # BACKTEST PERIOD
    # -----------------------------------------------------

    st.sidebar.divider()
    st.sidebar.subheader("Backtest Period")

    prices = pl.read_parquet(PRICES_FILE)

    available_start = prices["date"].min()
    available_end = prices["date"].max()

    default_start = setting(
        "start_date",
        max(date(2020, 1, 1), available_start),
    )

    default_end = setting("end_date", available_end)

    start_date = st.sidebar.date_input(
        "Start Date",
        value=default_start,
        min_value=available_start,
        max_value=available_end,
        key=f"start_date_{selected_strategy_id}",
    )

    end_date = st.sidebar.date_input(
        "End Date",
        value=default_end,
        min_value=available_start,
        max_value=available_end,
        key=f"end_date_{selected_strategy_id}",
    )

    # -----------------------------------------------------
    # FACTOR ALLOCATION
    # -----------------------------------------------------

    st.sidebar.divider()
    st.sidebar.subheader("Factor Allocation")

    st.sidebar.caption(
        "Allocate 100% across your selected factors."
    )

    factor_weights = setting(
        "factor_weights",
        {
            "momentum_12_1": 0.50,
            "volatility_252": 0.30,
            "price_to_sma_200": 0.20,
        },
    )

    momentum_default = int(
        factor_weights.get("momentum_12_1", 0.50) * 100
    )

    volatility_default = int(
        factor_weights.get("volatility_252", 0.30) * 100
    )

    trend_default = int(
        factor_weights.get("price_to_sma_200", 0.20) * 100
    )

    momentum = st.sidebar.slider(
        "Momentum",
        min_value=5,
        max_value=100,
        value=momentum_default,
        step=5,
        format="%d%%",
        key=f"momentum_{selected_strategy_id}",
    )

    volatility = st.sidebar.slider(
        "Volatility",
        min_value=0,
        max_value=100,
        value=volatility_default,
        step=5,
        format="%d%%",
        key=f"volatility_{selected_strategy_id}",
    )

    trend = st.sidebar.slider(
        "Trend",
        min_value=0,
        max_value=100,
        value=trend_default,
        step=5,
        format="%d%%",
        key=f"trend_{selected_strategy_id}",
    )

    total = momentum + volatility + trend

    st.sidebar.metric("Total Allocation", f"{total}%")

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

    # -----------------------------------------------------
    # BUILD CONFIGURATION
    # -----------------------------------------------------

    config = {
        "start_date": start_date,
        "end_date": end_date,
        "initial_capital": float(initial_capital),
        "top_n": int(top_n),
        "rebalance_frequency": frequency,
        "execution_delay": int(execution_delay),
        "benchmark_id": benchmark_id,
        "factor_weights": {
            "momentum_12_1": momentum / 100,
            "volatility_252": volatility / 100,
            "price_to_sma_200": trend / 100,
        },
    }

    update_strategy_config(selected_strategy_id, config)

    run_button = st.sidebar.button(
        "Run Backtest",
        type="primary",
        use_container_width=True,
        disabled=(
            not valid
            or start_date >= end_date
            or benchmark_id is None
            or status == "running"
        ),
        key=f"run_{selected_strategy_id}",
    )

    return selected_strategy_id, config, run_button


# =========================================================
# HEADER
# =========================================================

st.html("""
<div style="
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 1px solid #29323C;
    padding-bottom: 18px;
    margin-bottom: 24px;
">
    <div>
        <div style="
            color: #F2A900;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 2px;
            margin-bottom: 8px;
        ">
            CODESTREET FINANCE / QUANT ENGINE V1
        </div>

        <div style="
            color: #E6EAF0;
            font-size: 27px;
            font-weight: 700;
        ">
            Quantitative Research Terminal
        </div>

        <div style="
            color: #8793A1;
            font-size: 13px;
            margin-top: 7px;
        ">
            Factor-based portfolio construction · Backtesting · Performance intelligence
        </div>
    </div>

    <div style="text-align: right; padding-top: 5px;">
        <div style="
            color: #26C281;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 1px;
        ">
            ● RESEARCH ENVIRONMENT
        </div>

        <div style="
            color: #8793A1;
            font-size: 11px;
            margin-top: 6px;
        ">
            VERSION 1.0
        </div>
    </div>
</div>
""")



selected_strategy_id, config, run_button = render_sidebar()

# =========================================================
# RUN BACKTEST
# =========================================================

if run_button:

    try:
        set_strategy_running(selected_strategy_id)

        with st.spinner(
            f"Running {get_strategies()[selected_strategy_id]['name']}..."
        ):

            output = run_research_backtest(
                start_date=config["start_date"],
                end_date=config["end_date"],
                initial_capital=config["initial_capital"],
                top_n=config["top_n"],
                rebalance_frequency=config["rebalance_frequency"],
                execution_delay=config["execution_delay"],
                factor_weights=config["factor_weights"],
                benchmark_id=config["benchmark_id"],
            )

            save_strategy_output(
                selected_strategy_id,
                output,
                config,
            )

        st.success("Backtest completed successfully.")

    except Exception as exc:
        set_strategy_error(selected_strategy_id, exc)
        st.error(f"Backtest failed: {exc}")
        st.exception(exc)



# =========================================================
# LOAD SELECTED STRATEGY RESULTS
# =========================================================

strategies = get_strategies()

active_strategy = strategies[selected_strategy_id]

if active_strategy["output"] is not None:

    output = active_strategy["output"]
    saved_config = active_strategy["last_run_config"]

else:

    output = None
    saved_config = None


# =========================================================
# STRATEGY INFORMATION STRIP
# =========================================================

st.markdown("")

if output is not None:

    info_cols = st.columns(4)

    strategy_status = active_strategy["status"].upper()

    with info_cols[0]:
        st.markdown("**ACTIVE STRATEGY**")
        st.markdown(f"`{active_strategy['name']}`")

    with info_cols[1]:
        st.markdown("**BENCHMARK**")
        st.markdown(f"`{output['benchmark_name']}`")

    with info_cols[2]:
        st.markdown("**BACKTEST PERIOD**")
        st.markdown(
            f"`{saved_config['start_date']} → {saved_config['end_date']}`"
        )

    with info_cols[3]:
        st.markdown("**STATUS**")
        st.markdown(f"`{strategy_status}`")

st.divider()

# =========================================================
# DASHBOARD CONTENT
# =========================================================

if output is None:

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
    result = output["result"]
    analyzer = output["analyzer"]
    datasets = output["datasets"]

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
            &nbsp; | &nbsp; {output['benchmark_name']} Benchmark
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    tabs = st.tabs([
    "📈  Performance Overview",
    "💼  Portfolio Analytics",
    "⚖️  Strategy Comparison",
])

    # =====================================================
    # TAB 1: PERFORMANCE OVERVIEW
    # =====================================================

    with tabs[0]:


        st.markdown("### Performance Summary")

        # Primary performance metrics
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            metric_card(
                "TOTAL RETURN",
                percentage(metrics.get("total_return")),
                GOLD,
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

        # Secondary risk and return metrics
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            metric_card(
                "ANNUALIZED VOLATILITY",
                percentage(metrics.get("annualized_volatility")),
                SLATE,
            )

        with c2:
            metric_card(
                "CALMAR RATIO",
                number(metrics.get("calmar_ratio")),
                BLUE,
            )

        with c3:
            metric_card(
                "BEST DAY",
                percentage(metrics.get("best_day")),
              "#26C281",
            )

        with c4:
            metric_card(
                "WORST DAY",
                percentage(metrics.get("worst_day")),
                RED,
            )

        st.divider()


        st.divider()

        st.markdown("### Growth of ₹1 Invested")

        equity_curve = datasets.normalized_equity_curve().rename(
            {"normalized_equity": active_strategy["name"]}
        )

        render_time_chart(
            equity_curve,
            "Strategy Growth",
            y_title="Growth multiple",
            colors=[GOLD],
        )

        st.divider()
        st.markdown(
            f"### Strategy vs {output['benchmark_name']}"
        )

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

        with b1:
            metric_card(
                f"{output['benchmark_name']} RETURN",
                percentage(benchmark_metrics.get("total_return")),
                BLUE,
            )

        with b2:
            metric_card(
                f"{output['benchmark_name']} CAGR",
                percentage(benchmark_metrics.get("cagr")),
                BLUE,
            )

        with b3:
            metric_card(
                f"{output['benchmark_name']} SHARPE",
                number(benchmark_metrics.get("sharpe_ratio")),
                GOLD,
            )

        with b4:
            metric_card(
                f"{output['benchmark_name']} MAX DRAWDOWN",
                percentage(benchmark_metrics.get("maximum_drawdown")),
                RED,
            )

        st.write("")

        metric_card(
            "STRATEGY EXCESS CAGR",
            percentage(analyzer.excess_cagr()),
            GOLD,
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

    # =====================================================
    # TAB 3: STRATEGY COMPARISON
    # =====================================================


    # -----------------------------------------------------
    # FOOTER
    # -----------------------------------------------------

    st.divider()

    st.caption(
        "QUANT ENGINE V1.0  ·  Historical simulation only. "
        "Past performance does not guarantee future results."
    )


# =========================================================
# STRATEGY COMPARISON
# =========================================================

st.divider()

st.markdown("## ⚖️ Strategy Comparison")

render_strategy_comparison()