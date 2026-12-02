"""Step 3: the analysis on top of the clean data, saved as tables Tableau reads directly.

    python src/build_tableau_data.py

Reads data/clean/ (made by clean.py). Rules used here:
  * weeks start on Monday; deaths (weeks ending Friday) are moved to their Monday
  * PCR positivity = UKHSA's published 7-day rate for every year, so 2020-23 and 2024 are
    comparable; my own cases / tests version stays next to it as *_calc
  * months averaging under 1M PCR tests a week get flagged: fewer tests = positivity looks higher
  * the lag = weeks from the peak week of booster jabs to the peak week of each outcome,
    looking up to 12 weeks ahead

Outputs (data/tableau/):
    weekly_england.csv    one row per week (Mon start): the Autumn 2024 charts
    monthly_england.csv   one row per month: the 2020-23 history charts
    monthly_doses.csv     the same months, long shape: one row per month per dose type
    lag_comparison.csv    2021 vs 2024 booster campaigns lined up on "weeks since peak uptake"
    lag_long.csv          the same, long shape: one row per campaign / week / series
    lag_summary.csv       the headline numbers: how many weeks from peak jabs to peak outcome
    data_streams.csv      start / end / max / average of every data stream (the stats dashboard)
    milestones.csv        key dates for the dashed reference lines
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "tableau"

CAMPAIGN_2024 = (pd.Timestamp("2024-09-30"), pd.Timestamp("2025-01-29"))
FOLLOW_UP_2024_END = pd.Timestamp("2025-03-31")
HISTORIC = (pd.Timestamp("2020-12-01"), pd.Timestamp("2023-12-31"))
# 2021 booster window: from the start of the booster rollout to the end of 2023
CAMPAIGN_2021 = (pd.Timestamp("2021-09-16"), pd.Timestamp("2023-12-31"))
SECOND_DOSE_START = pd.Timestamp("2020-12-29")
LOW_TESTS_PER_WEEK = 1_000_000

MILESTONES = [
    ("2020-12-08", "First doses begin (UK)", "historic"),
    ("2021-04-04", "Second doses overtake first doses", "historic"),
    ("2021-09-16", "Booster (3rd dose) rollout begins (UK)", "historic"),
    ("2021-12-18", "Peak booster day: 850k jabs in England", "historic"),
    ("2023-05-05", "WHO ends the COVID-19 global emergency", "historic"),
    ("2024-09-30", "Autumn 2024 booster campaign starts (65+)", "autumn_2024"),
    ("2025-01-29", "Autumn 2024 campaign ends", "autumn_2024"),
]


def load_daily() -> pd.DataFrame:
    d = pd.read_csv(CLEAN / "daily_england.csv", parse_dates=["date"])
    in_2024 = (d.date >= CAMPAIGN_2024[0]) & (d.date <= CAMPAIGN_2024[1])
    d["period"] = np.select(
        [d.date < CAMPAIGN_2024[0] - pd.Timedelta(days=60),
         in_2024,
         (d.date > CAMPAIGN_2024[1]) & (d.date <= FOLLOW_UP_2024_END)],
        ["2020-23 history", "Autumn 2024: during campaign", "Autumn 2024: follow-up"],
        default="Autumn 2024: run-up")
    return d


def deaths_weekly() -> pd.Series:
    """ONS weekly death registrations (COVID on the certificate). Weeks end on a Friday,
    so each week is moved back 4 days to its Monday, to line up with the other weekly data."""
    d = pd.read_csv(CLEAN / "weekly_deaths_england.csv", parse_dates=["week_ending"])
    s = d.set_index("week_ending")["covid_deaths"]
    s.index = s.index - pd.Timedelta(days=4)
    return s


def build_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    sums = ["first_doses", "second_doses", "booster_doses_historic", "autumn24_doses_65plus",
            "hospital_admissions", "cases", "pcr_tests"]
    d = daily.set_index("date")
    w = d[sums].resample("W-MON", label="left", closed="left").sum(min_count=1)
    w["positivity_7day_ukhsa"] = d["positivity_7day_ukhsa"].resample("W-MON", label="left", closed="left").mean().round(2)
    w["positivity_weekly_calc"] = (100 * w["cases"] / w["pcr_tests"]).round(2)
    w = w.join(deaths_weekly(), how="left")
    # last week ending on/before 31 Mar 2025 (a half-week at the end looks like a fake crash)
    w = w.loc[: FOLLOW_UP_2024_END - pd.Timedelta(days=6)]
    w.index.name = "week_start"
    w["period"] = d["period"].resample("W-MON", label="left", closed="left").last()
    w["autumn_2024_window"] = w.index >= CAMPAIGN_2024[0]   # True = the weeks the 2024 charts use
    return w.reset_index()


def build_monthly(daily: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
    d = daily.set_index("date").loc[HISTORIC[0]:HISTORIC[1]]
    m = d[["first_doses", "second_doses", "booster_doses_historic", "hospital_admissions",
           "cases", "pcr_tests"]].resample("MS").sum(min_count=1)
    # deaths: weekly -> month of the week's Friday (when they were registered)
    dw = deaths_weekly()
    dw.index = dw.index + pd.Timedelta(days=4)
    m["covid_deaths"] = dw.resample("MS").sum().reindex(m.index)
    m["positivity_ukhsa"] = d["positivity_7day_ukhsa"].resample("MS").mean().round(2)
    m["positivity_monthly_calc"] = (100 * m["cases"] / m["pcr_tests"]).round(2)
    tests_per_week = m["pcr_tests"] / m.index.days_in_month * 7
    m["test_volume_flag"] = np.where(tests_per_week < LOW_TESTS_PER_WEEK,
                                     "Low test volume: may be inflated", "OK")
    m.index.name = "month"
    return m.reset_index()


def peak_lag(w: pd.DataFrame, dose_col: str, outcome: str, max_weeks: int) -> tuple:
    peak_week = w.loc[w[dose_col].idxmax(), "week_start"]
    after = w[(w.week_start >= peak_week) & (w.week_start <= peak_week + pd.Timedelta(weeks=max_weeks))]
    out_peak = after.loc[after[outcome].idxmax(), "week_start"]
    return peak_week, out_peak, int((out_peak - peak_week).days // 7)


def build_lag(weekly: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    camps = {
        "2021 booster (all adults)": ("booster_doses_historic", CAMPAIGN_2021),
        "Autumn 2024 booster (65+)": ("autumn24_doses_65plus", (CAMPAIGN_2024[0], FOLLOW_UP_2024_END)),
    }
    rows, summary = [], []
    for name, (dose_col, (start, end)) in camps.items():
        w = weekly[(weekly.week_start >= start) & (weekly.week_start <= end)].copy()
        peak = w.loc[w[dose_col].idxmax(), "week_start"]
        out = pd.DataFrame({
            "campaign": name,
            "week_start": w.week_start,
            "weeks_since_peak_uptake": ((w.week_start - peak).dt.days // 7).astype(int),
            "booster_doses": w[dose_col],
            "hospital_admissions": w.hospital_admissions,
            "covid_deaths": w.covid_deaths,
        })
        # each line as % of its own campaign max, so 2021 (millions) and 2024 (thousands) share one axis
        for c in ["booster_doses", "hospital_admissions", "covid_deaths"]:
            out[f"{c}_pct_of_max"] = (100 * out[c] / out[c].max()).round(1)
        rows.append(out)

        for outcome in ["hospital_admissions", "covid_deaths"]:
            # look for the outcome peak in the 12 weeks after peak uptake (that's the "lag")
            _, out_peak, lag = peak_lag(w, dose_col, outcome, 12)
            avg = w[outcome].mean()
            post = w[(w.week_start > out_peak)]
            below = post[post[outcome] < avg]
            # "settled": first week after which it stayed below the campaign-window average for 8+ weeks
            settled = None
            for wk in below.week_start:
                nxt = w[(w.week_start >= wk) & (w.week_start < wk + pd.Timedelta(weeks=8))]
                if len(nxt) == 8 and (nxt[outcome] < avg).all():
                    settled = wk
                    break
            summary.append({
                "campaign": name, "outcome": outcome,
                "outcome_label": {"hospital_admissions": "Hospital admissions", "covid_deaths": "COVID deaths"}[outcome],
                "peak_uptake_week": peak.date(), "outcome_peak_week": out_peak.date(),
                "lag_weeks": lag,
                "window_average": round(avg, 1),
                "settled_below_average_from": settled.date() if settled is not None else None,
                "weeks_until_settled": int((settled - peak).days // 7) if settled is not None else None,
            })
    return pd.concat(rows), pd.DataFrame(summary)


def build_streams(daily: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
    d = daily.set_index("date")
    dw = deaths_weekly()
    defs = [  # name, group, series, grain
        ("First doses", "Vaccines", d["first_doses"].loc[:"2023-12-31"], "daily"),
        ("Second doses", "Vaccines", d["second_doses"].loc[SECOND_DOSE_START:"2023-12-31"], "daily"),
        ("Booster / 3rd doses (2021-23)", "Vaccines", d["booster_doses_historic"].loc[CAMPAIGN_2021[0]:"2023-12-31"], "daily"),
        ("Autumn 2024 boosters (65+)", "Vaccines", d["autumn24_doses_65plus"], "daily"),
        ("Hospital admissions (2020-23)", "Outcomes", d["hospital_admissions"].loc[:"2023-12-31"], "daily"),
        ("Hospital admissions (Autumn 2024)", "Outcomes", d["hospital_admissions"].loc[CAMPAIGN_2024[0]:], "daily"),
        ("COVID deaths (2020-23)", "Outcomes", dw.loc[:"2023-12-31"], "weekly"),
        ("COVID deaths (Autumn 2024)", "Outcomes", dw.loc[CAMPAIGN_2024[0]:FOLLOW_UP_2024_END], "weekly"),
        ("PCR positivity (2020-23)", "Outcomes", d["positivity_7day_ukhsa"].loc["2020-12-01":"2023-12-31"], "daily"),
        ("PCR positivity (Autumn 2024)", "Outcomes", d["positivity_7day_ukhsa"].loc[CAMPAIGN_2024[0]:], "daily"),
    ]
    rows = []
    for name, group, s, grain in defs:
        s = s.dropna()
        s = s[s > 0] if group == "Vaccines" else s
        rows.append({"data_stream": name, "group": group, "grain": grain,
                     "start_date": s.index.min().date(), "end_date": s.index.max().date(),
                     "days_covered": (s.index.max() - s.index.min()).days,
                     "rows": len(s), "max_value": round(s.max(), 2), "avg_value": round(s.mean(), 2),
                     "total": round(s.sum()) if group == "Vaccines" or "admissions" in name or "deaths" in name else None})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    daily = load_daily()
    weekly = build_weekly(daily)
    monthly = build_monthly(daily, weekly)
    lag, lag_summary = build_lag(weekly)
    streams = build_streams(daily, weekly)
    ms = pd.DataFrame(MILESTONES, columns=["date", "label", "chart_group"])

    # long versions: one colour per dose type / series in Tableau, no Measure Names needed
    doses = monthly.melt(id_vars="month",
                         value_vars=["first_doses", "second_doses", "booster_doses_historic"],
                         var_name="dose_type", value_name="doses")
    doses["dose_type"] = doses["dose_type"].map({"first_doses": "1st dose", "second_doses": "2nd dose",
                                                 "booster_doses_historic": "Booster (3rd dose)"})
    lag_long = lag.melt(id_vars=["campaign", "week_start", "weeks_since_peak_uptake"],
                        value_vars=["booster_doses_pct_of_max", "hospital_admissions_pct_of_max",
                                    "covid_deaths_pct_of_max"],
                        var_name="series", value_name="pct_of_campaign_max")
    lag_long = lag_long[lag_long["weeks_since_peak_uptake"].between(-4, 26)]  # 1 month before to 6 months after
    lag_long["series"] = lag_long["series"].map({"booster_doses_pct_of_max": "Booster jabs",
                                                 "hospital_admissions_pct_of_max": "Hospital admissions",
                                                 "covid_deaths_pct_of_max": "COVID deaths"})

    outputs = {"weekly_england": weekly, "monthly_england": monthly, "monthly_doses": doses,
               "lag_comparison": lag, "lag_long": lag_long, "lag_summary": lag_summary,
               "data_streams": streams, "milestones": ms}
    for name, df in outputs.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"  {name + '.csv':22s} {len(df):5d} rows")
    print("\nHeadline lags:")
    print(lag_summary.to_string(index=False))


if __name__ == "__main__":
    main()
