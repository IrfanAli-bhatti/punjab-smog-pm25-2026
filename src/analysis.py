"""Summarise district PM2.5 and draw the figures.

Usage:
    python src/boundaries.py      # once, downloads boundaries + writes centroids
    python src/fetch_pm25.py      # optional, refreshes the PM2.5 data
    python src/analysis.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from boundaries import load_punjab_districts

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
WHO_24H = 15  # WHO 2021 air quality guideline, 24-hour mean PM2.5 (ug/m3)
WHO_ANNUAL = 5
COMPARE = "Islamabad (comparison)"

BG, INK, MUTED, ACCENT, GREY = "#F6F1E7", "#33302B", "#6B655C", "#C4511A", "#B9AB95"
SEQ = LinearSegmentedColormap.from_list("smog", ["#F3E6CF", "#E9B784", "#D67D45", "#B4471A", "#6E2410"])

plt.rcParams.update({
    "font.family": "serif", "figure.facecolor": BG, "axes.facecolor": BG,
    "savefig.facecolor": BG, "axes.edgecolor": MUTED, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False,
})

SOURCE = ("Data: CAMS global model via Open-Meteo (~45 km grid), daily means of hourly values, "
          "1 Oct to 16 Dec 2026. Model estimates, not station readings.\n"
          "Boundaries: GADM 4.1 via pakdata/gisdata (older 34-district layout). Analysis: Irfan Ali, Python.")


def load():
    df = pd.read_csv(ROOT / "data" / "raw" / "pm25_daily_open_meteo_cams.csv", parse_dates=["date"])
    df["month"] = df.date.dt.strftime("%b")
    return df


def summarise(df):
    s = df.groupby("district").agg(
        mean_pm25=("pm25_daily_mean", "mean"),
        max_daily_pm25=("pm25_daily_mean", "max"),
        days=("pm25_daily_mean", "size"),
        days_above_who=("pm25_daily_mean", lambda x: int((x > WHO_24H).sum())),
        days_above_100=("pm25_daily_mean", lambda x: int((x > 100).sum())),
    )
    for m in ["Oct", "Nov", "Dec"]:
        s[f"mean_{m.lower()}"] = df[df.month == m].groupby("district").pm25_daily_mean.mean()
    worst = df.loc[df.groupby("district").pm25_daily_mean.idxmax(), ["district", "date"]]
    s["worst_day"] = worst.set_index("district").date.dt.strftime("%Y-%m-%d")
    s["times_who_24h"] = s.mean_pm25 / WHO_24H
    s = s.round(1).sort_values("mean_pm25", ascending=False).reset_index()
    s.to_csv(ROOT / "data" / "processed" / "district_summary.csv", index=False)
    return s


def fig_ranking(s):
    d = s.sort_values("mean_pm25")
    fig, ax = plt.subplots(figsize=(9, 11))
    colors = [MUTED if n == COMPARE else (ACCENT if v >= 100 else GREY) for n, v in zip(d.district, d.mean_pm25)]
    ax.barh(d.district.str.replace(" (comparison)", ""), d.mean_pm25, color=colors, height=0.72)
    ax.axvline(WHO_24H, color="#2F6690", ls="--", lw=1.2)
    ax.text(WHO_24H + 1.5, -1.3, f"WHO 24-hour guideline: {WHO_24H}", color="#2F6690", fontsize=10)
    for i, v in enumerate(d.mean_pm25):
        ax.text(v + 1.5, i, f"{v:.0f}", va="center", fontsize=9.5, color=INK)
    ax.set_xlabel("Average PM2.5, µg/m³")
    ax.set_ylim(-2, len(d))
    ax.tick_params(axis="y", length=0, labelsize=10)
    n100 = int((s[s.district != COMPARE].mean_pm25 >= 100).sum())
    fig.suptitle("Every Punjab district averaged far above the WHO limit", x=0.04, ha="left", fontsize=20, y=0.985)
    fig.text(0.04, 0.945, f"Average PM2.5 by district, 1 Oct to 16 Dec 2026.\n{n100} districts averaged 100 µg/m³ or more (orange). Islamabad shown for comparison.",
             fontsize=11, color=MUTED, va="top")
    fig.text(0.04, 0.008, SOURCE, fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 0.9))
    fig.savefig(FIG / "01_district_ranking.png", dpi=180)
    plt.close(fig)


def fig_map(s, g):
    m = g.merge(s, on="district", how="left")
    fig, ax = plt.subplots(figsize=(9, 10))
    vmax = float(np.ceil(m.mean_pm25.max() / 10) * 10)
    m.plot(column="mean_pm25", cmap=SEQ, vmin=WHO_24H, vmax=vmax, edgecolor=BG, linewidth=1.2, ax=ax,
           legend=True, legend_kwds={"label": "Average PM2.5, µg/m³ (1 Oct to 16 Dec 2026)",
                                     "orientation": "horizontal", "shrink": 0.6, "pad": 0.02})
    # Label the five worst districts with values, plus a few reference cities, to keep the map readable
    top = set(m.nlargest(5, "mean_pm25").district)
    ref = {"Lahore", "Multan", "Rawalpindi", "Bahawalpur", "Dera Ghazi Khan", "Sialkot"}
    nudge = {"Nankana Sahib": (-0.05, 0.32), "Lahore": (0.5, -0.05), "Faisalabad": (0.0, -0.08)}
    pts = m.representative_point()
    for (_, r), pt in zip(m.iterrows(), pts):
        if r.district not in top | ref:
            continue
        dx, dy = nudge.get(r.district, (0, 0))
        big = r.district in top
        ax.annotate(f"{r.district}\n{r.mean_pm25:.0f}", (pt.x + dx, pt.y + dy), ha="center", va="center",
                    fontsize=8.5 if big else 7.5,
                    color="white" if (r.mean_pm25 > 95 and r.district != "Lahore") else INK,
                    fontweight="bold" if big else "normal")
    ax.set_axis_off()
    fig.suptitle("Central Punjab carries the heaviest smog", x=0.05, ha="left", fontsize=20, y=0.98)
    fig.text(0.05, 0.925, "Model estimate of average PM2.5 at each district's centre. Labelled: the five worst districts and a few reference cities.",
             fontsize=11, color=MUTED)
    fig.text(0.05, 0.06, SOURCE, fontsize=7.5, color=MUTED)
    fig.savefig(FIG / "02_punjab_pm25_map.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def fig_heatmap(df, s):
    order = [d for d in s.district if d != COMPARE] + [COMPARE]
    w = df.pivot(index="district", columns="date", values="pm25_daily_mean").loc[order]
    fig, ax = plt.subplots(figsize=(13, 10.5))
    im = ax.imshow(w.values, aspect="auto", cmap=SEQ, vmin=0, vmax=250, interpolation="nearest")
    ax.set_yticks(range(len(order)), [o.replace(" (comparison)", " *") for o in order], fontsize=8.5)
    ticks = [i for i, d in enumerate(w.columns) if d.day in (1, 15)]
    ax.set_xticks(ticks, [w.columns[i].strftime("%d %b") for i in ticks], fontsize=9)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("Daily PM2.5, µg/m³ (colour capped at 250)")
    cb.outline.set_visible(False)
    fig.suptitle("The smog season, day by day", x=0.02, ha="left", fontsize=20)
    fig.text(0.02, 0.935, "Each row is a district (worst at top), each column a day. * Islamabad shares a model grid cell with Rawalpindi.",
             fontsize=11, color=MUTED)
    fig.text(0.02, 0.01, SOURCE, fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    fig.savefig(FIG / "03_daily_heatmap.png", dpi=170)
    plt.close(fig)


def fig_weekly(df):
    import matplotlib.dates as mdates
    pun = df[df.district != COMPARE]
    # Weeks run Monday to Sunday; each point is drawn at the week's Monday
    rs = dict(rule="W-MON", label="left", closed="left")
    wk = pun.set_index("date").groupby("district").pm25_daily_mean.resample(**rs).mean().reset_index()
    band = wk.groupby("date").pm25_daily_mean.agg(["min", "median", "max"])
    isl = df[df.district == COMPARE].set_index("date").pm25_daily_mean.resample(**rs).mean()
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.fill_between(band.index, band["min"], band["max"], color=GREY, alpha=0.45, lw=0)
    ax.plot(band.index, band["median"], color=ACCENT, lw=2, marker="o", ms=4)
    ax.plot(isl.index, isl.values, color=MUTED, lw=2, marker="o", ms=4)
    ax.axhline(WHO_24H, color="#2F6690", ls="--", lw=1.2)
    pk = band["median"].idxmax()
    ax.annotate("Punjab median district", (pk, band["median"].max()), xytext=(-14, 6), textcoords="offset points",
                color=ACCENT, ha="right", fontsize=10)
    ax.text(isl.index[-1], isl.iloc[-1] - 12, "Islamabad", color=MUTED, ha="right", fontsize=10)
    ax.text(band.index[0], band["max"].max() * 0.97, "Shaded: range across 34 districts", color=MUTED, fontsize=9.5)
    ax.text(band.index[0], WHO_24H + 4, f"WHO 24-hour guideline ({WHO_24H})", color="#2F6690", fontsize=9.5)
    ax.set_ylabel("Weekly average PM2.5, µg/m³")
    ax.set_ylim(0, None)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.grid(axis="y", color="#E3DACB", lw=0.8)
    ax.set_axisbelow(True)
    fig.suptitle("The worst week: 30 November to 6 December", x=0.02, ha="left", fontsize=20)
    fig.text(0.02, 0.9, "Weekly average PM2.5, Monday to Sunday weeks, dated by the Monday (the first and last weeks are partial)",
             fontsize=11, color=MUTED)
    fig.text(0.02, 0.01, SOURCE, fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 0.9))
    fig.savefig(FIG / "04_weekly_trend.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    df = load()
    s = summarise(df)
    g = load_punjab_districts()
    fig_ranking(s)
    fig_map(s, g)
    fig_heatmap(df, s)
    fig_weekly(df)
    print(s.to_string())
