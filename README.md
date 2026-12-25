# Punjab Smog Season 2026: PM2.5 by District

How bad was the air across Punjab, Pakistan, during the 2026 smog season, and where was it worst?
This project uses open model data to compare **34 Punjab districts** day by day from
**1 October to 16 December 2026** (77 days), with Islamabad shown for comparison.

![Map of average PM2.5 by district](figures/02_punjab_pm25_map.png)

## Key findings (completed analysis)

| Finding | Value |
|---|---|
| District-days above the WHO 24-hour guideline (15 µg/m³) | **2,603 of 2,618 (99.4%)** |
| Highest district average | **Faisalabad, 116 µg/m³** (about 7.8× the WHO 24-hour guideline) |
| Districts averaging 100 µg/m³ or more | **9** (Faisalabad, Okara, Pakpattan, Jhang, Nankana Sahib, Sahiwal, Kasur, Toba Tek Singh, Sargodha) |
| Worst single day | **Faisalabad, 318 µg/m³ on 30 November 2026** |
| Worst week (median district) | **30 Nov to 6 Dec: 158 µg/m³** |
| Lowest district average | Chakwal, 36 µg/m³ (still above the guideline) |
| Islamabad average | 45 µg/m³ |

- The heaviest smog sat over **central Punjab** (Faisalabad, Okara, Pakpattan, Jhang, Sahiwal, Nankana Sahib), not only Lahore.
- In **25 of 34 districts, 1 to 16 December averaged higher than November**. The exceptions were Lahore, Gujranwala, Sheikhupura, Hafizabad and the north-western districts.
- The northern Potohar districts (Chakwal, Jhelum, Rawalpindi, Attock) and Bahawalpur had the lowest levels, but were still above the guideline on most days.

Full table: [`data/processed/district_summary.csv`](data/processed/district_summary.csv)

| | |
|---|---|
| ![Ranking](figures/01_district_ranking.png) | ![Weekly trend](figures/04_weekly_trend.png) |

![Daily heatmap](figures/03_daily_heatmap.png)

## Health burden (screening estimate)

About **144,000 deaths a year in Punjab** are linked to long-term PM2.5 (risk-model range 114,000 to 171,000), roughly one in
three non-communicable disease deaths. **This is a modelled estimate, not a count of recorded deaths**, and other
published methods would give about half as many. Method, sources, a check against government stations and limits:
[`docs/health_burden.md`](docs/health_burden.md)

| | |
|---|---|
| ![Risk map](figures/05_health_risk_map.png) | ![Top 10](figures/06_deaths_top10.png) |
| ![Scenarios](figures/07_cleaner_air_scenarios.png) | ![By month](figures/08_pm25_by_month.png) |

## Data

| Data | Source | Notes |
|---|---|---|
| PM2.5 | [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api), CAMS global model | Hourly values averaged to local (PKT) daily means. All 77 days have 24 hours. Open-Meteo data are CC BY 4.0. |
| District boundaries | [pakdata/gisdata](https://github.com/pakdata/gisdata) (from GADM 4.1) | Not stored here because GADM does not allow redistribution. `src/boundaries.py` downloads them. |

Each district is represented by the model value at its **geographic centre point**.

## Limitations (please read)

- These are **model estimates on a ~45 km grid, not ground station readings**. Real city-centre values can be higher or lower.
- One centre point per district: large districts (e.g. Bahawalpur, Dera Ghazi Khan) contain very different areas.
- Rawalpindi and Islamabad fall in the **same model grid cell**, so their values are identical.
- The boundary file uses an **older 34-district layout**. Punjab now has more districts (e.g. Chiniot, Murree, Talagang, Wazirabad are not separate here).
- The WHO 24-hour guideline is used as a reference line; comparing a multi-week average to a 24-hour guideline is only a rough yardstick.
- An earlier chart in this series used city points (not district centres) for 1 Oct to 12 Nov, so its numbers differ slightly.

## Proposed next steps (NOT done yet)

- District death rates and age structure instead of one national rate.
- A fuller check against ground monitors, month by month (only January to June 2026 averages are compared so far).

## How to run

```bash
pip install -r requirements.txt
python src/boundaries.py     # downloads boundaries, writes district centre points
python src/fetch_pm25.py     # optional: refresh PM2.5 from Open-Meteo
python src/analysis.py       # writes the summary table and the first four figures
python src/health_burden.py  # health burden tables and figures 05 to 08
```

## Repository structure

```
data/raw/pm25_daily_open_meteo_cams.csv   daily PM2.5 per district (tidy format)
data/processed/district_centroids.csv     district centre points used for the query
data/processed/district_summary.csv       per-district results
src/boundaries.py                         boundaries and centre points
src/fetch_pm25.py                         data download from Open-Meteo
src/analysis.py                           summary and figures
src/health_burden.py                      health burden estimate
docs/health_burden.md                     method, sources and limits
figures/                                  PNG charts and map
```

## Author

**Irfan Ali**, MS Health Informatics (COMSATS University Islamabad).
Interests: environmental health, GIS and spatial epidemiology, health data science.
[LinkedIn](https://www.linkedin.com/in/irfan-ali-bhatti)

Code: MIT licence. PM2.5 data: Open-Meteo / Copernicus CAMS (CC BY 4.0), please credit them if you reuse the data.
