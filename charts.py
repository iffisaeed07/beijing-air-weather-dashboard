"""Ten chart types required by the course, all consuming filtered data."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import seaborn as sns
import pandas as pd
from filters import measure_label, numeric_columns

NAVY = "#173C52"
TEAL = "#168786"
GOLD = "#D49842"
PALETTE = sns.color_palette("crest", 12)
SEASONS = ["Winter", "Spring", "Summer", "Autumn"]
sns.set_theme(style="whitegrid", context="notebook", rc={
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10,
    "axes.edgecolor": "#CCDADF", "grid.color": "#E5EDF0",
    "font.family": "DejaVu Sans", "text.color": NAVY, "axes.labelcolor": NAVY,
    "xtick.color": NAVY, "ytick.color": NAVY, "figure.facecolor": "white",
    "axes.facecolor": "white", "axes.spines.top": False, "axes.spines.right": False})


def canvas(title, xlabel="", ylabel="", size=(7.4, 4.6)):
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.set_axisbelow(True)
    return fig, ax


def empty(ax, message="No matching observations"):
    ax.text(0.5, 0.5, message, transform=ax.transAxes, ha="center", va="center",
            fontsize=12, color="#617C8A", wrap=True)
    ax.set_xticks([])
    ax.set_yticks([])


def sample_rows(data, limit=12000):
    return data.sample(limit, random_state=42) if len(data) > limit else data


def pie_chart(df, metric):
    fig, ax = canvas("Share of filtered readings by station")
    counts = df["station"].value_counts()
    if counts.empty:
        empty(ax)
    else:
        wedges, _, percent = ax.pie(counts, colors=PALETTE, startangle=90,
                                    autopct=lambda p: f"{p:.1f}%" if p >= 5 else "",
                                    wedgeprops={"edgecolor": "white", "linewidth": 1})
        for wedge, label in zip(wedges, percent):
            r, g, b, _ = wedge.get_facecolor()
            label.set_color("white" if .299*r + .587*g + .114*b < .52 else NAVY)
            label.set_fontsize(8)
        ax.legend(wedges, counts.index, title="Station", loc="center left",
                  bbox_to_anchor=(0.98, 0.5), fontsize=8, frameon=False)
        ax.set_aspect("equal")
    return fig


def histogram(df, metric):
    fig, ax = canvas(f"Distribution of {metric}", measure_label(metric), "Number of readings")
    data = df[metric].dropna()
    if data.empty:
        empty(ax)
    else:
        sns.histplot(data, bins=35, color=TEAL, edgecolor="white", ax=ax)
    return fig


def line_chart(df, metric):
    fig, ax = canvas(f"Monthly mean {metric}", "Month", measure_label(metric))
    monthly = df.set_index("timestamp")[metric].resample("MS").mean()
    if not monthly.notna().any():
        empty(ax)
    else:
        ax.plot(monthly.index, monthly.values, color=TEAL, linewidth=2, marker="o", markersize=3)
        fig.autofmt_xdate(rotation=30)
    return fig


def bar_chart(df, metric):
    fig, ax = canvas(f"Average {metric} by station", measure_label(metric), "Station")
    agg = df.groupby("station", observed=True)[metric].mean().dropna().sort_values()
    if agg.empty:
        empty(ax)
    else:
        ax.barh(agg.index, agg.values, color=TEAL)
        ax.bar_label(ax.containers[0], fmt="%.1f", padding=3, fontsize=8)
        ax.margins(x=.17)
    return fig


def scatter_chart(df, metric, x="TEMP"):
    fig, ax = canvas(f"{metric} versus {x}", measure_label(x), measure_label(metric))
    data = df[[x, metric]].dropna() if x != metric else pd.DataFrame()
    if data.empty:
        empty(ax, "Choose two different measures with available readings")
    else:
        shown = sample_rows(data, 8000)
        ax.scatter(shown[x], shown[metric], s=13, alpha=.28, color=TEAL, edgecolors="none")
        ax.set_title(f"{metric} versus {x} • {len(shown):,} plotted of {len(data):,}")
    return fig


def box_plot(df, metric):
    fig, ax = canvas(f"{metric} by season: spread and outliers", "Season", measure_label(metric))
    data = df[["season", metric]].dropna()
    if data.empty:
        empty(ax)
    else:
        order = [s for s in SEASONS if s in data["season"].values]
        sns.boxplot(data=data, x="season", y=metric, order=order, color=TEAL,
                    fliersize=1.6, linewidth=.9, ax=ax)
    return fig


def heatmap(df, metric):
    fig, ax = canvas("Pearson correlation of numeric measurements", size=(7.4, 5.2))
    cols = numeric_columns(df)
    if len(df) < 2 or len(cols) < 2:
        empty(ax, "At least two measures and two observations are needed")
    else:
        corr = df[cols].corr(min_periods=2)
        sns.heatmap(corr, cmap=sns.diverging_palette(245, 20, as_cmap=True), center=0,
                    vmin=-1, vmax=1, annot=len(cols) <= 12, fmt=".2f",
                    annot_kws={"size": 7}, linewidths=.3, square=True,
                    cbar_kws={"label": "Correlation (r)", "shrink": .85}, ax=ax)
        ax.tick_params(axis="x", rotation=45)
        ax.tick_params(axis="y", rotation=0)
    return fig


def area_chart(df, metric):
    fig, ax = canvas("Cumulative number of selected readings", "Date", "Cumulative records")
    cumulative = df.set_index("timestamp").resample("D").size().cumsum()
    if cumulative.empty:
        empty(ax)
    else:
        ax.fill_between(cumulative.index, cumulative.values, color=TEAL, alpha=.27)
        ax.plot(cumulative.index, cumulative.values, color=TEAL, linewidth=1.8)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        fig.autofmt_xdate(rotation=30)
    return fig


def count_plot(df, metric):
    fig, ax = canvas("Frequency of wind directions", "Wind direction", "Number of readings")
    if df.empty:
        empty(ax)
    else:
        order = df["wd"].value_counts().index.tolist()
        sns.countplot(data=df, x="wd", order=order, color=TEAL, ax=ax)
        ax.tick_params(axis="x", rotation=45)
    return fig


def violin_plot(df, metric):
    fig, ax = canvas(f"{metric} density by station", measure_label(metric), "Station", size=(7.4, 5.2))
    data = df[["station", metric]].dropna()
    if data.empty:
        empty(ax)
    else:
        shown = sample_rows(data)
        if shown[metric].nunique() < 2 or len(shown) < 2:
            empty(ax, "Not enough variation for a density estimate")
        else:
            sns.violinplot(data=shown, x=metric, y="station", color=TEAL,
                           inner="quart", cut=0, linewidth=.8, density_norm="width", ax=ax)
            ax.set_title(f"{metric} density by station • {len(shown):,} of {len(data):,} readings")
    return fig


CHARTS = [("Overview", "01 · Pie", pie_chart),
          ("Overview", "02 · Histogram", histogram),
          ("Time trends", "03 · Line", line_chart),
          ("Time trends", "08 · Area", area_chart),
          ("Station comparisons", "04 · Bar", bar_chart),
          ("Station comparisons", "06 · Box", box_plot),
          ("Relationships", "05 · Scatter", scatter_chart),
          ("Relationships", "07 · Heatmap", heatmap),
          ("Conditions and distribution", "09 · Count", count_plot),
          ("Conditions and distribution", "10 · Violin", violin_plot)]
