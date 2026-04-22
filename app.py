# app.py
import streamlit as st
import plotly.express as px

from data_loader import INDICATORS, load_all_indicators

st.set_page_config(
    page_title="World Bank Development Dashboard",
    page_icon="🌍",
    layout="wide",
)

st.title(" World Bank Development Indicators Dashboard")
st.caption(
    "Explore how countries differ across GDP, life expectancy, public spending, and emissions. "
    "Live data from the World Bank Open Data API."
)

# ---------- Load data ----------
data = load_all_indicators(2000, 2022)
indicator_names = list(INDICATORS.keys())

# ---------- Sidebar: controls ----------
st.sidebar.header("Controls")

x_axis    = st.sidebar.selectbox("X axis",       indicator_names, index=0)  # GDP
y_axis    = st.sidebar.selectbox("Y axis",       indicator_names, index=1)  # Life expectancy
size_axis = st.sidebar.selectbox("Bubble size",  indicator_names, index=5)  # Population
color_by  = st.sidebar.selectbox("Color by",     ["region", "income_level"], index=0)

regions = sorted(data["region"].dropna().unique())
selected_regions = st.sidebar.multiselect("Filter by region", regions, default=regions)

year = st.sidebar.slider("Year", 2000, 2022, 2020)

log_x = st.sidebar.checkbox("Log scale X", value=True)
log_y = st.sidebar.checkbox("Log scale Y", value=False)

# ---------- Filter ----------
df_year = data[(data["year"] == year) & (data["region"].isin(selected_regions))].copy()
df_year = df_year.dropna(subset=[x_axis, y_axis, size_axis])

# ---------- Tabs ----------
tab1, tab2, tab3 = st.tabs(["📊 Bubble plot", "📈 Trend over time", "📋 Source data"])

with tab1:
    st.subheader(f"{y_axis} vs {x_axis} — {year}")
    if df_year.empty:
        st.warning("No data matches these filters. Try widening the region selection or picking another year.")
    else:
        fig = px.scatter(
            df_year,
            x=x_axis, y=y_axis,
            size=size_axis, color=color_by,
            hover_name="country",
            hover_data={x_axis: ":,.2f", y_axis: ":,.2f", size_axis: ":,.0f",
                        "country_code": True, "income_level": True},
            log_x=log_x, log_y=log_y,
            size_max=60, height=620,
        )
        fig.update_layout(legend_title_text=color_by.replace("_", " ").title())
        st.plotly_chart(fig, use_container_width=True)

        st.markdown(
            f"Each bubble is a country in **{year}**. "
            f"Horizontal axis = **{x_axis}**, vertical axis = **{y_axis}**, "
            f"bubble size = **{size_axis}**. "
            "Click any group in the legend to hide/show it; hover over a bubble for the raw values."
        )

with tab2:
    st.subheader("Compare countries over time")
    defaults = ["United States", "China", "India", "Germany", "Nigeria", "Brazil"]
    all_countries = sorted(data["country"].dropna().unique())
    chosen = st.multiselect(
        "Countries",
        all_countries,
        default=[c for c in defaults if c in all_countries],
    )
    trend_metric = st.selectbox("Metric", indicator_names, index=0, key="trend_metric")

    tdf = data[data["country"].isin(chosen)].dropna(subset=[trend_metric])
    if tdf.empty:
        st.info("Pick at least one country.")
    else:
        fig2 = px.line(
            tdf.sort_values("year"),
            x="year", y=trend_metric, color="country",
            markers=True, height=520,
        )
        st.plotly_chart(fig2, use_container_width=True)

with tab3:
    st.subheader("Filtered source data")
    cols = ["country", "country_code", "region", "income_level", "year"] + indicator_names
    st.dataframe(df_year[cols].sort_values("country"), use_container_width=True)
    st.download_button(
        "Download this view as CSV",
        df_year[cols].to_csv(index=False).encode("utf-8"),
        file_name=f"world_bank_{year}.csv",
        mime="text/csv",
    )

with st.expander("ℹ️ Methodology & data sources"):
    st.markdown(
        """
**Source.** World Bank Open Data API (`https://api.worldbank.org/v2`). All numbers come
directly from the World Bank's published indicators — no manual labelling.

**Indicators used**

| Display name | World Bank code |
|---|---|
| GDP per capita (USD) | `NY.GDP.PCAP.CD` |
| Life expectancy (years) | `SP.DYN.LE00.IN` |
| Education spending (% GDP) | `SE.XPD.TOTL.GD.ZS` |
| Health spending (% GDP) | `SH.XPD.CHEX.GD.ZS` |
| CO2 emissions per capita (tons) | `EN.ATM.CO2E.PC` |
| Population | `SP.POP.TOTL` |

Region and income-level groupings come from the `/country` endpoint; aggregates
(e.g. "World", "High income") are excluded by filtering out rows whose `region.id == "NA"`.

**Caching.** All API responses are memoised with `@st.cache_data`, so only the first load hits the network.
"""
    )