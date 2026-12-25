"""Estimate deaths linked to long-term PM2.5 in Punjab, by district.

A screening-level health impact assessment, NOT a count of recorded deaths.

    deaths_i = population_i x baseline NCD death rate x (1 - 1 / HR(PM2.5_i))

HR is the GEMM NCD+LRI hazard ratio (Burnett et al. 2018, PNAS), ages 25+.
Sources and limits are listed in docs/health_burden.md.

Usage:
    python src/health_burden.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.colors import LinearSegmentedColormap

from analysis import FIG, ROOT
from boundaries import load_punjab_districts

# Clean white and deep teal look for figures 05 to 08
BG, INK, MUTED, ACCENT, GREY = "#FFFFFF", "#1D2B36", "#5D6B76", "#0F4C5C", "#A9C5CB"
SEQ = LinearSegmentedColormap.from_list("teal", ["#E3EFF1", "#A9CDD3", "#5E9DA8", "#23697A", "#0B3442"])
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "axes.edgecolor": "#C3CDD3",
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK,
})

THETA, SE, ALPHA, MU, NU, CF = 0.1430, 0.01807, 1.6, 15.5, 36.8, 2.4   # GEMM NCD+LRI, all ages 25+
NCD_DEATHS = 824_000          # Pakistan, 2023, all ages (Global Burden of Disease via Our World in Data)
PAK_DEATHS, PAK_CDR = 1_600_315, 6.47   # Pakistan 2023, UN WPP 2024
PAK_POP = PAK_DEATHS / PAK_CDR * 1000   # population implied by the two UN figures
DEATHS_25PLUS = 1_095_286     # Pakistan, 2023, UN WPP 2024
INJURY_SHARE = 103 / (446 + 824 + 103)  # share of all deaths due to injuries, 2023
WHO_RR10 = 1.095              # Orellano et al. 2024, per 10 ug/m3, natural mortality
GOLD = "#B07D2B"
NOTE = ("PM2.5: CAMS via Open-Meteo, 17 Dec 2025 to 16 Dec 2026 (model, not stations). Population: 2023 census. Risk: GEMM (Burnett et al. 2018).\n"
        "Death rate: Pakistan average, 2023, used for every district. Modelled estimates, not recorded deaths. Analysis: Irfan Ali, Python.")


def hr(c, theta=THETA):
    z = np.maximum(0, np.asarray(c, float) - CF)
    return np.exp(theta * np.log(1 + z / ALPHA) / (1 + np.exp(-(z - MU) / NU)))


def paf(c, theta=THETA):
    return 1 - 1 / hr(c, theta)


def load():
    pm = pd.read_csv(ROOT / "data/raw/pm25_monthly_dec2025_dec2026.csv")
    pop = pd.read_csv(ROOT / "data/raw/census2023_district_population.csv")
    d = pm.merge(pop.groupby("map_district", as_index=False).population_2023.sum(),
                 left_on="district", right_on="map_district", validate="1:1").drop(columns="map_district")
    assert len(d) == 34 and d.population_2023.sum() == 127_688_922
    return d


def total(d, c, theta=THETA, rate=NCD_DEATHS / PAK_POP):
    return float((d.population_2023 * rate * paf(c, theta)).sum())


def estimate(d):
    rate = NCD_DEATHS / PAK_POP
    t = d[["district", "population_2023", "annual_mean"]].copy()
    t["ncd_deaths_baseline"] = t.population_2023 * rate
    t["share_linked_pct"] = 100 * paf(t.annual_mean)
    for n, th in (("deaths", THETA), ("low", THETA - 1.96 * SE), ("high", THETA + 1.96 * SE)):
        t[n] = t.ncd_deaths_baseline * paf(t.annual_mean, th)
    t["deaths_per_100k"] = 1e5 * t.deaths / t.population_2023
    return t.sort_values("deaths", ascending=False).reset_index(drop=True)


def scenarios(d):
    base = total(d, d.annual_mean)
    rows = []
    for name, c in (("20% cleaner air everywhere", d.annual_mean * .8),
                    ("WHO interim target 1 (35 µg/m³)", d.annual_mean.clip(upper=35)),
                    ("Pakistan annual standard (15 µg/m³)", d.annual_mean.clip(upper=15)),
                    ("WHO guideline (5 µg/m³)", d.annual_mean.clip(upper=5))):
        rows.append((name, *[total(d, d.annual_mean, t) - total(d, c, t)
                             for t in (THETA, THETA - 1.96 * SE, THETA + 1.96 * SE)]))
    s = pd.DataFrame(rows, columns=["scenario", "fewer_deaths", "low", "high"])
    s["pct_of_burden"] = 100 * s.fewer_deaths / base
    return s


def sensitivity(d):
    c, natural = d.annual_mean, DEATHS_25PLUS * (1 - INJURY_SHARE) / PAK_POP
    af_who = 1 - WHO_RR10 ** (-(c - 5) / 10)
    return pd.DataFrame([
        ("Main estimate", total(d, c)),
        ("PM2.5 20% lower than the model", total(d, c * .8)),
        ("PM2.5 20% higher than the model", total(d, c * 1.2)),
        ("Baseline = all non-injury deaths at age 25+", total(d, c, rate=natural)),
        ("WHO-review risk (1.095 per 10), all non-injury deaths 25+", float((d.population_2023 * natural * af_who).sum())),
    ], columns=["choice", "deaths_per_year"])


def head(fig, title, sub, y=.9):
    fig.suptitle(title, x=.03, ha="left", fontsize=19, y=.975)
    fig.text(.03, y, sub, fontsize=11, color=MUTED, va="top")
    fig.text(.03, .015, NOTE, fontsize=7.6, color=MUTED)


def fig_map(t, g):
    m = g.merge(t, on="district")
    fig, ax = plt.subplots(figsize=(9, 10.2))
    fig.subplots_adjust(left=.03, right=.97, top=.87, bottom=.09)
    m.plot(column="share_linked_pct", cmap=SEQ, vmin=20, vmax=42, edgecolor=BG, linewidth=1.2, ax=ax, legend=True,
           legend_kwds={"label": "Share of non-communicable disease deaths linked to PM2.5, %",
                        "orientation": "horizontal", "shrink": .6, "pad": .02, "ticks": [20, 25, 30, 35, 40]})
    show = {"Faisalabad", "Sahiwal", "Okara", "Lahore", "Multan", "Rawalpindi", "Bahawalpur", "Rajanpur", "Chakwal"}
    for (_, r), p in zip(m.iterrows(), m.representative_point()):
        if r.district in show:
            dx = {"Lahore": .5, "Rawalpindi": .1}.get(r.district, 0)
            ax.annotate(f"{r.district}\n{r.share_linked_pct:.0f}%", (p.x + dx, p.y), ha="center", va="center", fontsize=8.5,
                        color="white" if r.share_linked_pct > 34 and r.district != "Lahore" else INK)
    ax.set_axis_off()
    head(fig, "Central Punjab has the highest modelled risk",
         "Estimated share of non-communicable disease deaths linked to a year of PM2.5", .925)
    fig.savefig(FIG / "05_health_risk_map.png", dpi=180); plt.close(fig)


def fig_top(t):
    d = t.head(10)[::-1]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(d.district, d.deaths, color=[ACCENT if x == "Lahore" else GREY for x in d.district], height=.62)
    ax.hlines(d.district, d.low, d.high, color=INK, lw=1.3)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.high + 250, i, f"{round(r.deaths, -2):,.0f}", va="center", fontsize=10.5)
    ax.set_xlim(0, d.high.max() * 1.12); ax.tick_params(axis="y", length=0, labelsize=11)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}"); ax.set_xlabel("Estimated deaths per year")
    fig.subplots_adjust(left=.17, right=.96, top=.82, bottom=.17)
    head(fig, "Lahore has the largest estimated toll",
         "Deaths per year linked to PM2.5, top 10 districts. Lines: 95% range from the risk model only.\nBig totals mostly reflect big populations.")
    fig.savefig(FIG / "06_deaths_top10.png", dpi=180); plt.close(fig)


def fig_scen(s):
    d = s[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.barh(d.scenario, d.fewer_deaths, color="#3F8391", height=.55)
    ax.hlines(d.scenario, d.low, d.high, color=INK, lw=1.3)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.high + 2000, i, f"{round(r.fewer_deaths, -3):,.0f}", va="center", fontsize=11)
    ax.set_xlim(0, d.high.max() * 1.14); ax.tick_params(axis="y", length=0, labelsize=10.5)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}"); ax.set_xlabel("Fewer estimated deaths per year, all Punjab")
    fig.subplots_adjust(left=.32, right=.96, top=.78, bottom=.23)
    head(fig, "What cleaner air could mean for Punjab",
         "Fewer deaths per year if each district's yearly PM2.5 came down. Lines: 95% range from the risk model only.", .885)
    fig.savefig(FIG / "07_cleaner_air_scenarios.png", dpi=180); plt.close(fig)


def fig_year(d):
    cols = list(d.columns[3:16]); w = d.population_2023 / d.population_2023.sum()
    jan_nov = cols[1:12]
    # December joins the two part-months, weighted by hours (360 and 384)
    dec = (d["2025-12b"] * 360 + d["2026-12a"] * 384) / 744
    v = [(d[c] * w).sum() for c in jan_nov] + [(dec * w).sum()]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec*".split()
    ax.bar(names, v, color=[ACCENT if x >= 100 else GREY for x in v], width=.68)
    for i, x in enumerate(v):
        ax.text(i, x + 2, f"{x:.0f}", ha="center", fontsize=10.5)
    ax.axhline(5, color=GOLD, ls="--", lw=1.3)
    ax.text(.985, .95, "Dashed line: WHO yearly guideline, 5", color=GOLD, fontsize=10, ha="right", transform=ax.transAxes)
    ax.set_ylabel("PM2.5, µg/m³"); ax.set_ylim(0, 150); ax.tick_params(axis="x", length=0)
    fig.subplots_adjust(left=.08, right=.97, top=.78, bottom=.17)
    head(fig, "Smog peaks in winter, but no month is clean",
         "Population-weighted PM2.5 across Punjab. Dark bars: 100 µg/m³ or more. *1 to 16 Dec 2026 joined with 17 to 31 Dec 2025.", .885)
    fig.savefig(FIG / "08_pm25_by_month.png", dpi=180); plt.close(fig)
    return v


if __name__ == "__main__":
    d = load(); t, s, k = estimate(d), scenarios(d), sensitivity(d)
    out = ROOT / "data/processed"
    t.round(1).to_csv(out / "health_burden_by_district.csv", index=False)
    s.round(1).to_csv(out / "health_burden_scenarios.csv", index=False)
    k.round(0).to_csv(out / "health_burden_sensitivity.csv", index=False)
    fig_map(t, load_punjab_districts()); fig_top(t); fig_scen(s); v = fig_year(d)
    print(t.round(1).to_string()); print(s.round(1).to_string()); print(k.round(0).to_string())
    print("TOTAL", t[["ncd_deaths_baseline", "deaths", "low", "high"]].sum().round(0).to_dict())
    print("pop-weighted annual", round((d.annual_mean * d.population_2023).sum() / d.population_2023.sum(), 1),
          "| simple mean", round(d.annual_mean.mean(), 1), "| months", np.round(v, 1), "| Pak pop", round(PAK_POP / 1e6, 1))
