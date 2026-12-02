"""Step 1: download every dataset, exactly as the sources send it.

    python src/fetch_data.py

Nothing is cleaned here: files land in data/raw_original/ untouched, so you can
always open them and see what the source actually gave you. src/clean.py does the rest.

Two sources, both from the UK Health Security Agency (UKHSA), both free under the
Open Government Licence:

1. UKHSA data dashboard (live, still updated): https://ukhsa-dashboard.data.gov.uk
   via its API at api.ukhsa-dashboard.data.gov.uk
   -> hospital admissions, deaths, PCR tests, cases, positivity, Autumn 2024 boosters
   Saved as JSON, one file per metric.

2. The old "Coronavirus (COVID-19) in the UK" dashboard (coronavirus.data.gov.uk).
   It was switched off in 2024 and UKHSA now keeps it as a download archive:
   https://ukhsa-dashboard.data.gov.uk/covid-19-archive-data-download
   -> 1st / 2nd / 3rd dose counts for 2020-2023, and weekly deaths back to March 2020
   The zips are huge (vaccinations.zip is 760 MB) but only 4 small CSVs are needed,
   so `remotezip` reads just those files out of the zip instead of downloading it all.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests
from remotezip import RemoteZip

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_original"

API = ("https://api.ukhsa-dashboard.data.gov.uk/themes/infectious_disease/sub_themes/respiratory"
       "/topics/COVID-19/geography_types/Nation/geographies/England/metrics/{metric}")

# saved file name -> UKHSA metric name
API_METRICS = {
    "daily_hospital_admissions_covid":     "COVID-19_healthcare_admissionByDay",
    "weekly_covid_deaths_by_registration": "COVID-19_deaths_ONSRegByWeek",
    "daily_pcr_tests":                     "COVID-19_testing_PCRcountByDay",
    "raw_daily_cases_by_specimen_date":    "COVID-19_cases_casesByDay",
    "pcr_test_positivity_rate_7day_avg":   "COVID-19_testing_positivity7DayRolling",
    "daily_booster_vaccinations_autumn24": "COVID-19_vaccinations_autumn24_dosesByDay",
}

ARCHIVE = "https://archive.ukhsa-dashboard.data.gov.uk/coronavirus-dashboard/{zip}"
# saved file name -> (zip, file inside the zip). These cover all 4 UK nations.
ARCHIVE_FILES = {
    "archive_first_doses":   ("vaccinations.zip", "Vaccinations/nation_newPeopleVaccinatedFirstDoseByVaccinationDate.csv"),
    "archive_second_doses":  ("vaccinations.zip", "Vaccinations/nation_newPeopleVaccinatedSecondDoseByVaccinationDate.csv"),
    "archive_third_doses":   ("vaccinations.zip", "Vaccinations/nation_newPeopleVaccinatedThirdInjectionByVaccinationDate.csv"),
    "archive_weekly_deaths": ("deaths.zip",       "Deaths/nation_newWeeklyNsoDeathsByRegDate.csv"),
}


def get_api_metric(metric: str) -> list[dict]:
    """The API hands out 365 rows a page, so keep following the `next` link."""
    url, params, rows = API.format(metric=metric), {"page_size": 365}, []
    while url:
        for attempt in range(4):
            try:
                r = requests.get(url, params=params, timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        page = r.json()
        rows += page["results"]
        url, params = page["next"], None  # `next` already carries the query string
    return rows


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)

    print("1. UKHSA data dashboard API")
    for name, metric in API_METRICS.items():
        rows = get_api_metric(metric)
        (RAW / f"{name}.json").write_text(json.dumps(rows, indent=1))
        dates = [r["date"] for r in rows]
        print(f"   {name + '.json':42s} {len(rows):6d} rows  {min(dates)} -> {max(dates)}")

    print("2. UKHSA COVID-19 archive (the old coronavirus.data.gov.uk)")
    for name, (zip_name, member) in ARCHIVE_FILES.items():
        with RemoteZip(ARCHIVE.format(zip=zip_name)) as z:
            data = z.read(member)
        (RAW / f"{name}.csv").write_bytes(data)
        print(f"   {name + '.csv':42s} {data.count(b'\n') - 1:6d} rows")


if __name__ == "__main__":
    main()
