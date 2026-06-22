import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from databricks import sql

st.set_page_config(
    page_title="Furlenco Ops Dashboard",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

      html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

      .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem 2.5rem 1.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
      }
      .main-header h1 { font-size: 2rem; font-weight: 700; margin: 0; letter-spacing: -0.5px; }
      .main-header p  { font-size: 0.9rem; color: #94a3b8; margin: 0.3rem 0 0; }

      .kpi-card {
        background: white;
        border-radius: 14px;
        padding: 1.4rem 1.6rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.07);
        border-top: 4px solid var(--accent);
        transition: box-shadow 0.2s;
        height: 100%;
      }
      .kpi-card:hover { box-shadow: 0 6px 24px rgba(0,0,0,0.12); }
      .kpi-label  { font-size: 0.78rem; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 0.5rem; }
      .kpi-value  { font-size: 2.2rem; font-weight: 700; color: #1e293b; line-height: 1; }
      .kpi-sub    { font-size: 0.82rem; color: #94a3b8; margin-top: 0.3rem; }
      .kpi-delta-pos { color: #10b981; font-weight: 600; }
      .kpi-delta-neg { color: #ef4444; font-weight: 600; }

      .section-title { font-size: 1rem; font-weight: 600; color: #1e293b; margin-bottom: 0.8rem; }
      .chart-card {
        background: white;
        border-radius: 14px;
        padding: 1.4rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.07);
      }
      footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

COLORS = {
    "activations": "#2563eb",
    "pickups":     "#f59e0b",
    "returns":     "#ef4444",
}


# ── Data loading ──────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def _connection():
    return sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"].replace("https://", ""),
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
    )


@st.cache_data(ttl=3600, show_spinner=False)
def load_data(months: int = 18) -> pd.DataFrame:
    query = f"""
    WITH activations AS (
        SELECT
            DATE_TRUNC('month', i.activation_date)  AS month,
            COUNT(DISTINCT i.id)                    AS activated_items,
            0                                       AS picked_up_items,
            0                                       AS returns_placed
        FROM furlenco_silver.order_management_systems_evolve.items i
        WHERE i.activation_date IS NOT NULL
          AND i.is_migrated_for_evolve = 'false'
          AND i.activation_date <= CURRENT_DATE
        GROUP BY 1
    ),
    pickups AS (
        SELECT
            DATE_TRUNC('month', i.pickup_date)      AS month,
            0                                       AS activated_items,
            COUNT(DISTINCT i.id)                    AS picked_up_items,
            0                                       AS returns_placed
        FROM furlenco_silver.order_management_systems_evolve.items i
        WHERE i.pickup_date IS NOT NULL
          AND i.is_migrated_for_evolve = 'false'
          AND i.pickup_date <= CURRENT_DATE
        GROUP BY 1
    ),
    returns AS (
        SELECT
            DATE_TRUNC('month',
                CAST(CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', ri.created_at) AS DATE)
            )                                       AS month,
            0                                       AS activated_items,
            0                                       AS picked_up_items,
            COUNT(DISTINCT ri.id)                   AS returns_placed
        FROM furlenco_silver.order_management_systems_evolve.return_items ri
        WHERE ri.state != 'CANCELLED'
          AND ri.created_at <= CURRENT_TIMESTAMP
        GROUP BY 1
    ),
    combined AS (
        SELECT month, activated_items, picked_up_items, returns_placed FROM activations
        UNION ALL
        SELECT month, activated_items, picked_up_items, returns_placed FROM pickups
        UNION ALL
        SELECT month, activated_items, picked_up_items, returns_placed FROM returns
    )
    SELECT
        month,
        SUM(activated_items)  AS activated_items,
        SUM(picked_up_items)  AS picked_up_items,
        SUM(returns_placed)   AS returns_placed
    FROM combined
    WHERE month >= ADD_MONTHS(DATE_TRUNC('month', CURRENT_DATE), -{months})
    GROUP BY 1
    ORDER BY 1
    """
    conn = _connection()
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
    df = pd.DataFrame(rows, columns=cols)
    df["month"] = pd.to_datetime(df["month"]).dt.to_period("M").dt.to_timestamp()
    df["month_label"] = df["month"].dt.strftime("%b %Y")
    return df


# ── Helper ────────────────────────────────────────────────────────────────────

def _fmt(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


def _delta_html(curr: int, prev: int) -> str:
    if prev == 0:
        return ""
    pct = (curr - prev) / prev * 100
    cls = "kpi-delta-pos" if pct >= 0 else "kpi-delta-neg"
    arrow = "▲" if pct >= 0 else "▼"
    return f'<span class="{cls}">{arrow} {abs(pct):.1f}%</span> vs last month'


def _kpi_card(label: str, value: int, prev: int, accent: str) -> str:
    return f"""
    <div class="kpi-card" style="--accent:{accent}">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{_fmt(value)}</div>
      <div class="kpi-sub">{_delta_html(value, prev)}&nbsp;</div>
    </div>
    """


# ── Charts ────────────────────────────────────────────────────────────────────

def _trend_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    specs = [
        ("activated_items", "Activations",  COLORS["activations"]),
        ("picked_up_items", "Pickups",      COLORS["pickups"]),
        ("returns_placed",  "Returns",      COLORS["returns"]),
    ]
    for col, name, color in specs:
        fig.add_trace(go.Scatter(
            x=df["month_label"], y=df[col],
            mode="lines+markers",
            name=name,
            line=dict(color=color, width=2.5, shape="spline", smoothing=0.8),
            marker=dict(size=6, color=color),
            hovertemplate=f"<b>{name}</b><br>%{{x}}<br>%{{y:,}}<extra></extra>",
            fill="tozeroy",
            fillcolor=color.replace(")", ",0.07)").replace("rgb", "rgba") if color.startswith("rgb") else color + "12",
        ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="white", plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=dict(size=12)),
        xaxis=dict(showgrid=False, tickangle=-30, tickfont=dict(size=11)),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False, tickformat=","),
        hovermode="x unified",
        height=380,
    )
    return fig


def _bar_chart(df: pd.DataFrame, col: str, label: str, color: str) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df["month_label"], y=df[col],
        marker_color=color,
        marker_opacity=0.85,
        hovertemplate=f"<b>{label}</b><br>%{{x}}<br>%{{y:,}}<extra></extra>",
    ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="white", plot_bgcolor="white",
        xaxis=dict(showgrid=False, tickangle=-45, tickfont=dict(size=10)),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False, tickformat=","),
        height=280,
    )
    return fig


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Header
    st.markdown(
        """
        <div class="main-header">
          <h1>🏠 Furlenco Operations Dashboard</h1>
          <p>Monthly activations · pickups · returns — last 18 months</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar controls
    with st.sidebar:
        st.header("Controls")
        lookback = st.slider("Months of history", 6, 36, 18, step=3)
        if st.button("🔄 Refresh data"):
            load_data.clear()
            st.rerun()

    # Load
    with st.spinner("Loading data…"):
        df = load_data(lookback)

    if df.empty:
        st.error("No data returned. Check Databricks connection.")
        return

    # Current + previous month values
    curr = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else curr

    # ── KPI Row ──
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            _kpi_card("Activations", int(curr["activated_items"]),
                      int(prev["activated_items"]), COLORS["activations"]),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            _kpi_card("Pickups", int(curr["picked_up_items"]),
                      int(prev["picked_up_items"]), COLORS["pickups"]),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            _kpi_card("Returns Placed", int(curr["returns_placed"]),
                      int(prev["returns_placed"]), COLORS["returns"]),
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Trend Chart ──
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Monthly Trend — All Metrics</div>', unsafe_allow_html=True)
    st.plotly_chart(_trend_chart(df), use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Individual Bar Charts ──
    b1, b2, b3 = st.columns(3)
    for col_container, metric_col, metric_label, color in [
        (b1, "activated_items", "Activations by Month",   COLORS["activations"]),
        (b2, "picked_up_items", "Pickups by Month",        COLORS["pickups"]),
        (b3, "returns_placed",  "Returns Placed by Month", COLORS["returns"]),
    ]:
        with col_container:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.markdown(f'<div class="section-title">{metric_label}</div>', unsafe_allow_html=True)
            st.plotly_chart(_bar_chart(df, metric_col, metric_label, color), use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Raw Data + Download ──
    with st.expander("View raw data"):
        display = df[["month_label", "activated_items", "picked_up_items", "returns_placed"]].copy()
        display.columns = ["Month", "Activations", "Pickups", "Returns Placed"]
        st.dataframe(display.set_index("Month"), use_container_width=True)
        st.download_button(
            "⬇ Download CSV",
            data=display.to_csv(index=False),
            file_name="furlenco_ops_monthly.csv",
            mime="text/csv",
        )

    st.caption(f"Data refreshes every hour · Catalog: furlenco_silver · Timezone: IST")


if __name__ == "__main__":
    main()
