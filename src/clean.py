"""Step 2: clean the raw downloads into one daily table for England (+ weekly deaths).

    python src/clean.py

Reads data/raw_original/ (made by fetch_data.py), writes data/clean/:
    daily_england.csv          one row per day, Mar 2020 to Mar 2025: every dose type + every outcome
    weekly_deaths_england.csv  one row per ONS registration week (weeks end on a Friday)

The cleaning rules are the ones from my presentation (slide 4), plus a few checks.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_original"
OUT = ROOT / "data" / "clean"
OUT.mkdir(parents=True, exist_ok=True)

ENGLAND = "E92000001"
START, END = pd.Timestamp("2020-03-01"), pd.Timestamp("2025-03-31")   # last day of the 2024 follow-up
CAMPAIGN_2024 = (pd.Timestamp("2024-09-30"), pd.Timestamp("2025-01-29"))
SECOND_DOSE_START = pd.Timestamp("2020-12-29")


# ===== 1. LOAD + FILTER =====
# API files: a list of records. Some metrics are split by sex and age group, so keep
# only the "everyone" rows (sex = all) or the rows would be counted 2-3 times.
def load_api(name, age="all"):
    df = pd.DataFrame(json.loads((RAW / f"{name}.json").read_text()))
    df = df[(df["sex"] == "all") & (df["age"] == age)]
    return df[["date", "metric_value"]].rename(columns={"metric_value": "value"})


# Archive files: one row per nation per day. Keep England only.
def load_archive(name):
    df = pd.read_csv(RAW / f"{name}.csv")
    print(f"   {name}: nations = {sorted(df['area_name'].unique())}")
    df = df[df["area_code"] == ENGLAND]
    return df[["date", "value"]]


print("1. loading + filtering to England")
tables = {
    "first_doses":            load_archive("archive_first_doses"),
    "second_doses":           load_archive("archive_second_doses"),
    "booster_doses_historic": load_archive("archive_third_doses"),
    "autumn24_doses_65plus":  load_api("daily_booster_vaccinations_autumn24", age="65+"),
    "hospital_admissions":    load_api("daily_hospital_admissions_covid"),
    "cases":                  load_api("raw_daily_cases_by_specimen_date"),
    "pcr_tests":              load_api("daily_pcr_tests"),
    "positivity_7day_ukhsa":  load_api("pcr_test_positivity_rate_7day_avg"),
}

# ===== 2. TYPES + DUPLICATE CHECK =====
print("2. fixing types, checking for duplicate days")
for name, df in tables.items():
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    dupes = df["date"].duplicated().sum()
    assert dupes == 0, f"{name} has {dupes} duplicate days"
    print(f"   {name:24s} {len(df):5d} days  {df['date'].min().date()} -> {df['date'].max().date()}")

# ===== 3. ONE TABLE, ONE ROW PER DAY =====
# join everything on date, then make sure every calendar day exists
# (so a "7-day" rolling window is really 7 days, even if a source skipped a day)
daily = pd.concat([df.set_index("date")["value"].rename(name) for name, df in tables.items()],
                  axis=1, sort=True)
daily = daily.loc[START:END].asfreq("D")
daily.index.name = "date"

# ===== 4. THE CLEANING RULES (slide 4) =====
print("4. applying the cleaning rules")
# a. nobody could get a second dose before 29 Dec 2020 (21 days after the first jabs)
early = (daily.index < SECOND_DOSE_START) & (daily["second_doses"] > 0)
print(f"   a. second doses before 29 Dec 2020 set to 0: {early.sum()} days")
daily.loc[daily.index < SECOND_DOSE_START, "second_doses"] = 0

# b. Autumn 2024 doses only count inside the campaign (30 Sep 2024 - 29 Jan 2025);
#    a missing day inside the campaign = 0 jabs
in_2024 = (daily.index >= CAMPAIGN_2024[0]) & (daily.index <= CAMPAIGN_2024[1])
daily.loc[~in_2024, "autumn24_doses_65plus"] = np.nan
daily.loc[in_2024, "autumn24_doses_65plus"] = daily.loc[in_2024, "autumn24_doses_65plus"].fillna(0)
print(f"   b. Autumn 2024 doses kept for {in_2024.sum()} campaign days, total {daily['autumn24_doses_65plus'].sum():,.0f}")

# c. my own positivity (cases / PCR tests over 7 days), next to UKHSA's published one.
#    Missing days count as 0 in the rolling sums.
cases7 = daily["cases"].fillna(0).rolling(7).sum()
tests7 = daily["pcr_tests"].fillna(0).rolling(7).sum()
daily["positivity_7day_calc"] = (100 * cases7 / tests7.replace(0, np.nan)).round(2)
print("   c. own 7-day positivity added (cases / tests)")

# d. impossible values: no negative counts, positivity between 0 and 100
counts = ["first_doses", "second_doses", "booster_doses_historic", "autumn24_doses_65plus",
          "hospital_admissions", "cases", "pcr_tests"]
assert (daily[counts].fillna(0) >= 0).all().all(), "negative counts!"
assert daily["positivity_7day_ukhsa"].dropna().between(0, 100).all(), "positivity out of range!"
print("   d. no negative counts, positivity within 0-100")

daily.reset_index().to_csv(OUT / "daily_england.csv", index=False)

# ===== 5. WEEKLY DEATHS: STITCH THE TWO SOURCES =====
# The archive has 2020-2023, the live API starts in Jan 2021. Check they agree where they
# overlap, then use the archive for 2020 and the API from 2021.
print("5. weekly deaths")
arch = load_archive("archive_weekly_deaths").assign(date=lambda d: pd.to_datetime(d["date"]))
live = load_api("weekly_covid_deaths_by_registration").assign(date=lambda d: pd.to_datetime(d["date"]))
both = arch.merge(live, on="date", suffixes=("_archive", "_api"))
diff = (both["value_archive"] - both["value_api"]).abs().max()
print(f"   {len(both)} overlapping weeks, biggest difference = {diff:.0f} deaths")
assert diff == 0, "archive and API disagree!"
deaths = pd.concat([arch[arch["date"] < live["date"].min()], live]).sort_values("date")
deaths = deaths[(deaths["date"] >= START) & (deaths["date"] <= END + pd.Timedelta(days=4))]
deaths = deaths.rename(columns={"date": "week_ending", "value": "covid_deaths"})
deaths.to_csv(OUT / "weekly_deaths_england.csv", index=False)

print(f"\nsaved data/clean/daily_england.csv ({len(daily)} days) "
      f"and data/clean/weekly_deaths_england.csv ({len(deaths)} weeks)")
