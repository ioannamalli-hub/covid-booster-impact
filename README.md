# Do COVID boosters actually work? 💉📉

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-E97627?logo=tableau&logoColor=white)
![Data: UKHSA](https://img.shields.io/badge/data-UKHSA%20(OGL%20v3)-2a6fb0)

![Key numbers](charts/banner.png)

Everyone has an opinion on COVID jabs. I wanted to see what the **actual numbers** say.

So I lined up **every COVID vaccine dose given in England** (all 125M+ of them) against hospital
admissions, deaths and PCR positivity, from the first jab in December 2020 to the Autumn 2024
booster campaign. Then I asked: when jabs go up, what happens next, and how long does it take?

> **TL;DR:** In Autumn 2024, hospital admissions peaked **1 week** after peak booster uptake and
> deaths **2 weeks** after, then both dropped below average and stayed there. In 2021 the jabs
> worked too (deaths fell from **31K a month to under 500**), but the winter 2021 booster ran
> straight into **Omicron**, so the lag got messy. Boosters work, *if the timing is right*.

*A 2025 project, built for 24COP511 Big Data Analytics & Visualisation.
Python for the data pipeline, Tableau for the analysis and dashboards.*

**🔗 Interactive dashboards on Tableau Public: [1. Autumn 2024](https://public.tableau.com/app/profile/ioanna.malli4218/viz/covid_boosters/1_Autumn2024booster) · [2. Vaccines 2020-23](https://public.tableau.com/app/profile/ioanna.malli4218/viz/covid_boosters/2_Vaccines2020-23) · [3. Lag 2021 vs 2024](https://public.tableau.com/app/profile/ioanna.malli4218/viz/covid_boosters/3_Lag2021vs2024)**

### The dashboards (built in Tableau)

| | |
|---|---|
| ![Autumn 2024 booster](charts/dashboards/1_autumn_2024.png) | ![Vaccines 2020-23](charts/dashboards/2_vaccines_2020_23.png) |
| **1. Autumn 2024 booster**: jabs, admissions, deaths and positivity on the same weeks | **2. Vaccines 2020-23**: every dose type vs outcomes, with the rollout milestones |
| ![Lag 2021 vs 2024](charts/dashboards/3_lag_2021_vs_2024.png) | ![Data overview](charts/dashboards/4_data_overview.png) |
| **3. Lag 2021 vs 2024**: both campaigns lined up on weeks since peak jabs | **4. Data overview**: the 10 UKHSA data streams behind it |

---

## The 3 questions

1. **Autumn 2024 (65+):** did booster uptake line up with drops in admissions, deaths and positivity?
2. **2020–2023:** what happened after each campaign (1st, 2nd, 3rd dose)?
3. **Time lag:** how long from "peak jabs" to "things get better", and was it different in 2021 vs 2024?

## 1. Autumn 2024: textbook 📚

![Autumn 2024](charts/autumn_2024.png)

- **7 million** booster jabs for over-65s, with the peak in the week of **7 October 2024** (1.7M in one week 🤯)
- 🏥 **Admissions** peaked 1 week later at ~3,000 a week, and were below the average **5 weeks** after peak jabs. They stayed there all the way to March.
- 🕯️ **Deaths** peaked 2 weeks after peak jabs (273 in a week), then dropped.
- 🧪 **PCR positivity** fell from **14% to 2%** by January.

Matches the research: published studies find a 2–4 week gap between boosters and fewer
hospitalisations/deaths (that's roughly how long your immune system takes to respond).

## 2. 2020–2023: the big picture

![History](charts/history_2020_2023.png)

- **1st and 2nd doses (early 2021):** admissions fell from **102K in January 2021 to 2.5K by May**. Deaths from 31K a month to under 500. Huge.
- **Boosters (late 2021):** 14.4M jabs in December 2021 alone, but **Omicron** arrived at the same time and admissions went *up* to 54K in January 2022.
- **Plot twist that's actually good news:** even during Omicron, deaths peaked at ~4.9K a month, **6x lower** than January 2021 with way more cases. The jabs didn't stop people catching it, but they stopped a lot of people dying from it.

## 3. The lag: 2021 vs 2024 ⏱️

![Lag](charts/lag_2021_vs_2024.png)

Both campaigns lined up on "weeks since peak uptake", each scaled to its own max so millions
(2021) and thousands (2024) fit on one axis.

| | 2021 booster (all adults) | Autumn 2024 booster (65+) |
|---|---|---|
| Peak jabs | week of 13 Dec 2021 | week of 7 Oct 2024 |
| Admissions peak | **+3 weeks** (Omicron surge) | **+1 week** |
| Deaths peak | **+5 weeks** | **+2 weeks** |
| Admissions stay below average from | 68 weeks later 😬 | **5 weeks later** |
| Deaths stay below average from | 47 weeks later | 14 weeks later |

**Why so different?** In 2024 the campaign started *before* the winter wave got going and only
targeted the most at-risk group. In 2021 the booster was a race against a brand new, super
contagious variant. Same jabs, different conditions.

## How I did it

1. **Get the data** straight from UKHSA: the live data dashboard API, plus the archive of the old COVID dashboard
2. **Clean it**: England only, one row per day, the cleaning rules below, and checks that the two sources agree
3. **Pin the campaign dates** onto the outcome time series
4. **Roll it up** daily → weekly → monthly so the noise doesn't fool me
5. **Measure the lag**: weeks from peak jabs to peak outcome, and to "stays below average"
6. **Visualise it** in Tableau: 4 dashboards with reference lines for the averages and the rollout milestones

### The dashboards

| Dashboard | What it shows |
|---|---|
| 1. Autumn 2024 booster | Weekly jabs, admissions, deaths and positivity stacked on the same weeks, plus the lag KPIs |
| 2. Vaccines 2020-23 | Monthly doses by type vs admissions, deaths and positivity, with the rollout milestones |
| 3. Lag 2021 vs 2024 | Both booster campaigns lined up on "weeks since peak jabs" |
| 4. Data overview | The 10 data streams and how much time each covers |

Sheet-by-sheet details are in [tableau/README.md](tableau/README.md).

```
├── data/
│   ├── raw_original/          # the downloads exactly as UKHSA sends them (JSON + CSV)
│   ├── clean/                 # daily_england.csv + weekly_deaths_england.csv (made by clean.py)
│   └── tableau/               # the tables the dashboards run on
├── src/
│   ├── fetch_data.py          # 1. downloads everything from UKHSA
│   ├── clean.py               # 2. England only, one row per day, cleaning rules + checks
│   ├── build_tableau_data.py  # 3. weekly/monthly rollups, lag calculation, Tableau tables
│   └── preview_charts.py      # the PNGs in this README
├── tableau/
│   ├── covid_boosters.twbx    # the Tableau workbook, extracts packed in (open this one)
│   ├── covid_boosters.twb     # the same workbook, reading the CSVs live
│   └── README.md              # what's in it + how to publish
└── charts/
```

### Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_data.py          # ~2 min
python src/clean.py
python src/build_tableau_data.py
python src/preview_charts.py
```

Then open `tableau/covid_boosters.twbx` in Tableau (or the `.twb` to read the fresh CSVs live).

## Skills this project shows

- **Getting messy public data**: a paginated REST API plus reading single files out of a 760 MB remote zip, without downloading it all
- **Cleaning with checks**: one row per day, duplicate/negative/range checks, and proof that two sources agree before stitching them together
- **Time-series analysis**: weekly/monthly rollups, rolling 7-day rates, peak-to-peak lag, campaign alignment
- **Dashboard design in Tableau**: 4 dashboards, shared time axes, reference lines for averages and milestones
- **Being honest about limits**: correlation vs causation, testing-volume bias, different target groups

## The data

Two sources, both from the **UK Health Security Agency (UKHSA)**, England only:

1. **[UKHSA data dashboard](https://ukhsa-dashboard.data.gov.uk/)** (via its API): the live source
2. **The old [Coronavirus (COVID-19) in the UK](https://ukhsa-dashboard.data.gov.uk/covid-19-archive-data-download) dashboard** (coronavirus.data.gov.uk): switched off in 2024, now a UKHSA download archive. It's the only place the 2020-23 dose counts still exist

| Data | Source | Used |
|---|---|---|
| 1st / 2nd / 3rd doses a day | archive | Dec 2020 – Dec 2023 |
| Autumn 2024 booster doses (65+) | data dashboard | 30 Sep 2024 – 29 Jan 2025 |
| Hospital admissions a day | data dashboard | Aug 2020 – Mar 2025 |
| COVID deaths a week (ONS registrations) | archive (2020) + data dashboard (2021 on) | Mar 2020 – Mar 2025 |
| PCR tests, cases, 7-day positivity | data dashboard | Mar 2020 – Mar 2025 |

### Data cleaning choices

- **Autumn 2024** = 30 Sep 2024 to 29 Jan 2025, with outcomes followed to 31 Mar 2025 (2-month follow-up)
- Second doses before **29 Dec 2020** set to 0 (nobody was due one yet)
- Missing days count as 0 in rolling sums
- Weeks start on Monday. Deaths are registered in weeks ending Friday, so each death week is moved to its Monday
- The last half-week of March 2025 is dropped (otherwise it looks like admissions crashed to zero 🙃)
- **Doses by vaccination date**, not publish date: publish dates bunch up after weekends and bank holidays, which would blur the lag
- **One positivity measure for every year**: UKHSA's published 7-day rate. My own cases ÷ tests version is kept next to it as `*_calc` to compare
- **Checks in the code**: no duplicate days, no negative counts, and the archive and live deaths match exactly in the 152 weeks they overlap

### Things to keep in mind 🧐

- This is **correlation, not causation**. Variants, seasons, lockdowns and people's behaviour all change at the same time as the jabs.
- 2021 boosters were for **all adults**, 2024 only for **65+**, but admissions and deaths are for all ages in both.
- After free testing ended (April 2022), far fewer people did PCR tests, so positivity from late 2022 is probably **inflated** (only people with symptoms were testing). Those months are flagged in the data.
- Deaths are "COVID mentioned on the death certificate", national level only, so they can't be split by vaccination status.

## References

- Bernal, J.L. et al. (2021) Effectiveness of the Pfizer-BioNTech and Oxford-AstraZeneca vaccines on COVID-19 related symptoms, hospital admissions, and mortality in older adults in England. *BMJ*, 373, n1088.
- Jain, A. et al. (2024) The impact of the 2022 spring COVID-19 booster vaccination programme on hospital occupancy in England. *PLOS Global Public Health*, 4(1).
- Kirwan, P.D. et al. (2022) Trends in COVID-19 hospital outcomes in England before and after vaccine introduction. *Nature Communications*, 13, 4834.
- Kohli, M. et al. (2024) The potential clinical impact and cost-effectiveness of the updated COVID-19 mRNA Autumn 2024 vaccines in the United Kingdom. *Journal of Medical Economics*, 27(1).
- Arbel, R. et al. (2022) Second booster vaccine and COVID-19 mortality in adults 60 to 100 years old. *NEJM*, 386(11).

---

*Contains public sector information from the UK Health Security Agency, licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).*
