"""Quick static previews for the README (the real dashboards live in Tableau).

    python src/preview_charts.py

Each chart stacks "jabs" on top and "outcome" underneath on the same date axis,
so you can eyeball the lag without squinting at two y-axes.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "data" / "tableau"
OUT = ROOT / "charts"
JAB = "#1baf7a"
OUTCOME = {"hospital_admissions": "#eb6834", "covid_deaths": "#6250d6", "positivity_7day_ukhsa": "#e34948"}
DOSE = {"first_doses": "#2a78d6", "second_doses": "#1baf7a", "booster_doses_historic": "#eda100"}
INK, INK2, GRID, BG = "#0b0b0b", "#52514e", "#e6e5e0", "#fcfcfb"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": BG,
    "axes.facecolor": BG,
})


def thousands(ax):
    ax.yaxis.set_major_formatter(plt.FuncFormatter(
        lambda v, _: f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.0f}K" if v >= 1e3 else f"{v:.0f}"))


def autumn_2024() -> None:
    w = pd.read_csv(T / "weekly_england.csv", parse_dates=["week_start"])
    w = w[(w.week_start >= "2024-09-30")]
    fig, axes = plt.subplots(4, 1, figsize=(11, 10), sharex=True,
                             gridspec_kw={"height_ratios": [1.1, 1, 1, 1], "hspace": 0.35})
    panels = [("autumn24_doses_65plus", "Booster jabs a week (65+)", JAB),
              ("hospital_admissions", "Hospital admissions a week", OUTCOME["hospital_admissions"]),
              ("covid_deaths", "COVID deaths a week", OUTCOME["covid_deaths"]),
              ("positivity_7day_ukhsa", "PCR positivity (%)", OUTCOME["positivity_7day_ukhsa"])]
    peak = w.loc[w.autumn24_doses_65plus.idxmax(), "week_start"]
    for ax, (col, title, color) in zip(axes, panels):
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        s = w.dropna(subset=[col])
        if col == "autumn24_doses_65plus":
            ax.bar(s.week_start, s[col], width=5, color=color)
        else:
            ax.plot(s.week_start, s[col], color=color, lw=2.2)
            ax.axhline(s[col].mean(), color=INK2, lw=1, ls=":")
            ax.text(s.week_start.iloc[-1], s[col].mean(), " average", color=INK2, va="bottom", ha="right", fontsize=9)
            # outcome peak = highest week from the jab peak onwards (same rule as lag_summary.csv)
            after = s[s.week_start >= peak]
            top = after.loc[after[col].idxmax()]
            lag = (top.week_start - peak).days // 7
            text = "peaked the same week as the jabs" if lag == 0 else f"peaked {lag} week{'s' if lag != 1 else ''} after peak jabs"
            ax.annotate(text,
                        (top.week_start, top[col]), xytext=(14, -4), textcoords="offset points",
                        color=INK, fontsize=10, va="top")
        ax.axvline(peak, color=INK2, lw=1, ls="--")
        ax.set_title(title, loc="left", color=INK, fontsize=12)
        thousands(ax)
    axes[0].text(peak, axes[0].get_ylim()[1] * 0.95, "  peak jabs", color=INK2, va="top", fontsize=10)
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.suptitle("Autumn 2024 booster (65+) vs what happened next, England",
                 x=0.06, ha="left", fontsize=15, color=INK, y=0.97)
    fig.savefig(OUT / "autumn_2024.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def history() -> None:
    m = pd.read_csv(T / "monthly_england.csv", parse_dates=["month"])
    ms = pd.read_csv(T / "milestones.csv", parse_dates=["date"])
    ms = ms[(ms.chart_group == "historic") & ~ms.label.str.startswith("Peak")]
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True, gridspec_kw={"hspace": 0.35})
    ax = axes[0]
    bottom = 0
    for col, label in [("first_doses", "1st dose"), ("second_doses", "2nd dose"), ("booster_doses_historic", "Booster")]:
        v = m[col].fillna(0)
        ax.bar(m.month, v, width=26, bottom=bottom, color=DOSE[col], label=label, edgecolor=BG, linewidth=1)
        bottom = bottom + v
    ax.legend(frameon=False, ncol=3, loc="upper right")
    ax.set_title("Vaccine doses a month", loc="left", color=INK, fontsize=12)
    for ax, col, title in [(axes[1], "hospital_admissions", "Hospital admissions a month"),
                           (axes[2], "covid_deaths", "COVID deaths a month")]:
        ax.plot(m.month, m[col], color=OUTCOME[col], lw=2.2)
        ax.set_title(title, loc="left", color=INK, fontsize=12)
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        thousands(ax)
        for d in ms.date:
            ax.axvline(d, color=INK2, lw=1, ls="--")
    short = {"First doses begin (UK)": "1st doses", "Second doses overtake first doses": "2nd doses",
             "Booster (3rd dose) rollout begins (UK)": "boosters", "WHO ends the COVID-19 global emergency": "WHO: emergency over"}
    for d, lab in zip(ms.date, ms.label):
        axes[2].text(d, axes[2].get_ylim()[1] * 0.97, " " + short.get(lab, lab), color=INK2, fontsize=9, va="top")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.suptitle("COVID vaccine rollout vs hospital admissions and deaths, England 2020-23",
                 x=0.06, ha="left", fontsize=15, color=INK, y=0.97)
    fig.savefig(OUT / "history_2020_2023.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def lag_2021_vs_2024() -> None:
    lag = pd.read_csv(T / "lag_comparison.csv")
    lag = lag[lag.weeks_since_peak_uptake.between(-4, 16)]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, (camp, g) in zip(axes, lag.groupby("campaign")):
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.fill_between(g.weeks_since_peak_uptake, g.booster_doses_pct_of_max, color=JAB, alpha=0.25, lw=0)
        ax.plot(g.weeks_since_peak_uptake, g.booster_doses_pct_of_max, color=JAB, lw=2, label="booster jabs")
        ax.plot(g.weeks_since_peak_uptake, g.hospital_admissions_pct_of_max, color=OUTCOME["hospital_admissions"], lw=2.2, label="admissions")
        ax.plot(g.weeks_since_peak_uptake, g.covid_deaths_pct_of_max, color=OUTCOME["covid_deaths"], lw=2.2, label="deaths")
        ax.axvline(0, color=INK2, lw=1, ls="--")
        ax.set_title(camp, loc="left", color=INK, fontsize=12)
        ax.set_xlabel("weeks since peak booster uptake")
        ax.xaxis.set_major_locator(plt.MultipleLocator(4))
    axes[0].set_ylabel("% of the campaign's own max")
    axes[1].legend(frameon=False, loc="upper right")
    fig.suptitle("Same jab peak, very different aftermath: 2021 vs 2024",
                 x=0.06, ha="left", fontsize=15, color=INK, y=1.02)
    fig.savefig(OUT / "lag_2021_vs_2024.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    autumn_2024()
    history()
    lag_2021_vs_2024()
    print("charts/ updated")
