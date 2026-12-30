"""Beijing air-quality dashboard. Start: python -m streamlit run app.py"""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
from filters import load_data, numeric_columns, apply_filters, summary_metrics, measure_label
from charts import CHARTS, scatter_chart

st.set_page_config(page_title="Beijing Air & Weather", page_icon="🌿",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1500px;}
[data-testid="stMetric"] {background: #eef6f6; padding: 15px 18px;
 border: 1px solid #d1e4e4; border-radius: 12px;}
[data-testid="stMetricLabel"] {color: #274b5d;}
.dash-tag {color: #177d7c; text-transform: uppercase; font-weight: 700;
 font-size: .8rem; letter-spacing: .11em; margin-bottom: 5px;}
.stCaption {line-height: 1.5;}
</style>
<div class="dash-tag">Exploratory data analysis | Environmental monitoring</div>
""", unsafe_allow_html=True)
st.title("Beijing Air & Weather")
st.caption("Explore hourly measurements from 12 monitoring stations, March 2013 to February 2017. "
           "Change any sidebar filter to update all ten charts and the KPI cards.")


@st.cache_data(show_spinner="Loading and cleaning original monitoring data…")
def cached_data():
    return load_data()


try:
    data, cleaning = cached_data()
except (FileNotFoundError, ValueError) as error:
    st.error(str(error))
    st.stop()

columns = numeric_columns(data)
start, end = data["timestamp"].min().date(), data["timestamp"].max().date()
stations = sorted(data["station"].unique().tolist())
winds = sorted(data["wd"].unique().tolist())


def reset_filters():
    for key in list(st.session_state):
        if key.startswith("filter_"):
            del st.session_state[key]
    st.session_state["filter_station"] = "All stations"

with st.sidebar:
    st.header("Explore the data")
    st.caption("All filters apply together.")
    st.button("Reset / clear filters", on_click=reset_filters, width="stretch")
    dates = st.date_input("Date range", (start, end), min_value=start, max_value=end,
                          key="filter_dates", format="YYYY-MM-DD")
    station = st.selectbox("Monitoring station", ["All stations", *stations], key="filter_station")
    chosen_winds = st.multiselect("Wind directions (empty = all)", winds, key="filter_winds",
                                  placeholder="All directions")
    metric = st.selectbox("Measurement", columns, index=columns.index("PM2.5"),
                          format_func=measure_label, key="filter_metric")
    lo, hi = float(data[metric].min()), float(data[metric].max())
    if lo == hi:
        bounds = (lo, hi)
        st.caption(f"All available values equal {lo:g}.")
    else:
        bounds = st.slider(f"{measure_label(metric)} range", min_value=lo, max_value=hi,
                           value=(lo, hi), key=f"filter_range_{metric}",
                           step=max((hi-lo)/1000, .001), format="%.2f")
    keyword = st.text_input("Keyword search", placeholder="e.g. Dongsi or Winter",
                            key="filter_search")
    other_columns = [c for c in columns if c != metric]
    x_axis = st.selectbox("Scatter plot X-axis", other_columns,
                          index=other_columns.index("TEMP") if "TEMP" in other_columns else 0,
                          format_func=measure_label, key=f"filter_scatter_{metric}")
    st.divider()
    st.caption("Source: UCI Machine Learning Repository • CC BY 4.0")
    st.markdown("[Dataset and license](https://doi.org/10.24432/C5RK5G)")

if not isinstance(dates, (list, tuple)) or len(dates) != 2:
    st.info("Select both the start and end dates in the sidebar to apply your date range.")
    st.stop()

filtered = apply_filters(data, dates[0], dates[1], station, chosen_winds,
                         metric, bounds, keyword)
metrics = summary_metrics(filtered, metric)


def fmt(v):
    return f"{v:,.2f}" if pd.notna(v) else "—"


kpis = st.columns(4)
kpis[0].metric("Matching records", f"{metrics['records']:,}")
kpis[1].metric(f"Mean {measure_label(metric)}", fmt(metrics["mean"]))
kpis[2].metric("Highest reading", fmt(metrics["high"]))
kpis[3].metric("Lowest reading", fmt(metrics["low"]))
st.caption(f"{len(filtered):,} of {len(data):,} cleaned records match the current filters. "
           "Missing values for the selected measure are excluded by its range filter.")

if filtered.empty:
    st.warning("No observations match. Change a filter or select Reset / clear filters.")
else:
    avg_station = filtered.groupby("station", observed=True)[metric].mean().dropna()
    if not avg_station.empty:
        top = avg_station.idxmax()
        st.info(f"Current selection: {top} has the highest average {measure_label(metric)} "
                f"({avg_station.max():,.2f}). This describes the filtered sample, not causation.")

CAPTIONS = {
    "01 · Pie": "Proportions of observations among stations, not shares of pollution.",
    "02 · Histogram": "How frequently the selected measurement falls in each interval.",
    "03 · Line": "Monthly mean calculated from the filtered hourly measurements.",
    "08 · Area": "Running total of selected observations, highlighting data coverage over time.",
    "04 · Bar": "Station means compare typical reading levels.",
    "06 · Box": "Median, middle 50% and potential outliers by season.",
    "05 · Scatter": "Relationship between two measurements; a fixed random sample of at most 8,000 complete pairs keeps the chart readable.",
    "07 · Heatmap": "Pairwise Pearson correlation; missing values are excluded pair by pair. Correlation is not causation.",
    "09 · Count": "Number of selected observations by recorded wind direction.",
    "10 · Violin": "Estimated density and quartiles by station, using up to 12,000 randomly sampled observations; width is scaled per station."
}
for group in dict.fromkeys(entry[0] for entry in CHARTS):
    st.subheader(group)
    chart_cols = st.columns(2)
    for col, (_, label, draw) in zip(chart_cols, [e for e in CHARTS if e[0] == group]):
        with col:
            with st.container(border=True):
                st.markdown(f"**{label}**")
                fig = draw(filtered, metric, x_axis) if draw is scatter_chart else draw(filtered, metric)
                st.pyplot(fig, width="stretch")
                plt.close(fig)
                st.caption(CAPTIONS[label])

with st.expander("Data cleaning report and filtered records"):
    st.write(f"Original: **{cleaning['raw_rows']:,} rows · {cleaning['raw_columns']} columns · "
             f"{cleaning['files']} original CSV files**")
    st.write(f"Invalid station/timestamp removed: {cleaning['invalid_keys_removed']:,}; "
             f"duplicate station-hours removed: {cleaning['duplicate_keys_removed']:,}; "
             f"missing PM2.5 rows removed: {cleaning['missing_pm25_removed']:,}. "
             f"Clean rows: **{cleaning['clean_rows']:,}**.")
    report = pd.DataFrame({"Missing before": pd.Series(cleaning["missing_before"]),
                           "Missing after": pd.Series(cleaning["missing_after"])}).fillna(0).astype(int)
    st.dataframe(report, width="stretch")
    st.caption("Other unavailable numerical readings stay missing; no sensor readings are invented. "
               "Unknown wind directions remain a labeled category.")
    st.dataframe(filtered.head(200), width="stretch")
    st.caption("Preview shows up to 200 selected observations.")
    st.download_button("Download filtered CSV", lambda: filtered.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_beijing_air_quality.csv", mime="text/csv")

st.divider()
st.caption("Data: Chen, S. (2017). Beijing Multi-Site Air Quality [Dataset]. "
           "UCI Machine Learning Repository. CC BY 4.0. "
           "https://doi.org/10.24432/C5RK5G")
