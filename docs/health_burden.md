# Health burden estimate: method, sources and limits

**This is a screening-level estimate from a model. It is not a count of recorded deaths.**

## Result

About **144,000 deaths a year in Punjab** are linked to long-term PM2.5 (range 114,000 to 171,000).
The range covers the uncertainty of the risk model only. The table below shows that other choices move the answer more.

| Choice | Deaths per year |
|---|---|
| Main estimate | 144,000 |
| PM2.5 20% lower than the model | 128,000 |
| PM2.5 20% higher than the model | 157,000 |
| Baseline = all non-injury deaths at age 25+ | 177,000 |
| WHO-review risk (1.095 per 10 µg/m³), same wider baseline | 221,000 |

**Other methods give lower numbers.** The State of Global Air 2024 figures reported for Pakistan (256,000 air pollution deaths in 2021,
58% from outdoor PM) imply about 148,000 outdoor PM deaths for the *whole country*. Punjab has just over half of the population,
so a simple share would be about 77,000. GEMM is known to give much higher results than the Global Burden of Disease
method (8.9 against 4.0 million deaths worldwide in 2015, Burnett et al. 2018).

## Method

`deaths = population × baseline death rate × (1 − 1/HR)`

`HR = exp( θ · ln(1 + z/α) / (1 + exp(−(z − μ)/ν)) )`, `z = max(0, PM2.5 − 2.4)`,
with θ = 0.1430 (SE 0.01807), α = 1.6, μ = 15.5, ν = 36.8 (GEMM NCD+LRI, ages 25+).

| Input | Value | Source |
|---|---|---|
| PM2.5 | Yearly mean per district, 17 Dec 2025 to 16 Dec 2026 (8,760 hours) | CAMS global model via Open-Meteo |
| Population | 127,688,922 | 2023 census district table (Wikipedia); the sum matches the official total |
| Non-communicable disease (NCD) deaths | 824,000, Pakistan, 2023 | Global Burden of Disease via Our World in Data |
| Population of Pakistan | 247.3 million, from 1,600,315 deaths and a rate of 6.47 per 1,000 | UN World Population Prospects 2024 |
| Deaths at age 25+ (sensitivity) | 1,095,286, Pakistan, 2023 | UN World Population Prospects 2024 |
| Risk function | GEMM | Burnett et al. 2018, PNAS, doi:10.1073/pnas.1803222115 |
| Risk function (sensitivity) | 1.095 per 10 µg/m³ | Orellano et al. 2024, doi:10.3389/ijph.2024.1607683 |

## Check against government stations

EPA Punjab published January to June 2026 averages. For 28 districts in both sources:

- Average of districts: **59 µg/m³ (this model) and 57 µg/m³ (stations)**
- District by district the match is only moderate: correlation 0.54, typical gap 15 µg/m³
- Stations read much lower than the model in Faisalabad (50 against 81), Sargodha, Sialkot and Gujranwala,
  and higher in Lahore (89 against 68), Sheikhupura and Rajanpur

So the Punjab total is more reliable than the **ranking of districts**. The station data also have gaps:
17 stations were active in January and 56 by June, and many districts have only one.

## Limits

- One national death rate is used for every district. Real rates differ by age, income and access to care,
  so differences between districts here come only from PM2.5 and population.
- The baseline is NCD deaths at all ages. It leaves out lower respiratory infections (estimate too low)
  and includes a small number of NCD deaths under age 25 (estimate too high).
- Children are not covered by the risk function.
- PM2.5 is the model value at each district's centre, on a ~45 km grid.
- Three districts are slightly above 84 µg/m³, the highest level in the GEMM studies.
- One year of PM2.5 stands in for long-term exposure. 2023 population is not projected to 2026.
- Newer districts are merged into the 34-district map: Chiniot (Jhang), Murree (Rawalpindi), Kot Addu (Muzaffargarh),
  Wazirabad (Gujranwala), Mandi Bahauddin (Gujrat). Talagang and Taunsa are already inside the Chakwal and Dera Ghazi Khan totals.

`data/raw/epa_punjab_h1_2026.csv` source: EPA Punjab, Bi-Annual Air Quality Report, January to June 2026.
