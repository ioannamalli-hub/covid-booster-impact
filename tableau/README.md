# The Tableau workbook

`covid_boosters.twb` reads the CSVs in `../data/tableau/` (made by `src/build_tableau_data.py`).
Each CSV is its own data source, so there are no joins to get wrong.

## Dashboard 1: Autumn 2024 booster (65+)

| Sheet | Data | What it shows |
| --- | --- | --- |
| 2024 booster jabs | `weekly_england.csv` | Booster jabs a week for over-65s, 30 Sep 2024 to 29 Jan 2025 |
| 2024 hospital admissions | `weekly_england.csv` | Admissions a week to 31 Mar 2025, with the period average |
| 2024 COVID deaths | `weekly_england.csv` | Deaths a week (ONS registrations), with the average |
| 2024 PCR positivity | `weekly_england.csv` | UKHSA's 7-day positivity, with the average |
| Lag KPIs | `lag_summary.csv` | Weeks from peak jabs to peak admissions / deaths, 2021 vs 2024 |

All four time charts share the same weeks on the x axis, so you read the lag straight down the page.

## Dashboard 2: Vaccines 2020-23

| Sheet | Data | What it shows |
| --- | --- | --- |
| Doses by month | `monthly_doses.csv` | 1st, 2nd and booster doses a month, stacked |
| Admissions by month | `monthly_england.csv` | Hospital admissions a month |
| Deaths by month | `monthly_england.csv` | COVID deaths a month |
| Positivity by month | `monthly_england.csv` | PCR positivity, red when weekly tests fell under 1M (may be inflated) |

Dashed lines mark the milestones: 1st doses (8 Dec 2020), 2nd doses overtaking 1st (4 Apr 2021),
boosters (16 Sep 2021), and the WHO ending the emergency (5 May 2023).

## Dashboard 3: Lag 2021 vs 2024

| Sheet | Data | What it shows |
| --- | --- | --- |
| Lag 2021 / Lag 2024 | `lag_long.csv` | Jabs, admissions and deaths as % of each campaign's own max, lined up on weeks since peak jabs |
| Lag KPIs | `lag_summary.csv` | The headline lags |

## Dashboard 4: Data overview

| Sheet | Data | What it shows |
| --- | --- | --- |
| Data streams | `data_streams.csv` | How many days each of the 10 data streams covers |

## Publishing to Tableau Public

Tableau Public only publishes **extracts**, not live links to CSV files.
`covid_boosters.twbx` is the packaged version with all 6 extracts already inside: open it and
use **File → Save to Tableau Public**.

To publish from the `.twb` instead, turn each of the 6 data sources into an extract first:

1. Open the workbook. If Tableau can't find the CSVs, point it to `data/tableau/`.
2. Click the **Data Source** tab (bottom left).
3. At the top right, switch **Connection** from **Live** to **Extract**.
4. Use the data source dropdown at the top left to repeat for each of the 6 sources:
   Weekly (England), Monthly 2020-23 (England), Monthly doses by type, Lag 2021 vs 2024,
   Lag summary, Data streams.
5. Go back to any sheet. Tableau asks where to save the extract files: put them in `tableau/`
   (they're ignored by git).
6. **File → Save to Tableau Public**.

If the publish still fails with "data source isn't an extract", check **Data** menu → each
source → **Extract Data… → Extract**, and close any data source you're not using.
