# Data notes

This project combines four public sources. Raw API responses are cached in `data/raw/` (gitignored); cleaned tables are written to `data/processed/` and can be rebuilt from the scripts.

## 1. World Bank — World Development Indicators (WDI)

- **API:** `https://api.worldbank.org/v2/country/{codes}/indicator/{indicator}`
- **Countries:** Nigeria (NGA), Ghana (GHA), Côte d'Ivoire (CIV), Senegal (SEN), Kenya (KEN), South Africa (ZAF), Egypt (EGY), India (IND), Vietnam (VNM).
- **Period:** 2000–2024.
- **Indicators:**
  - `EG.ELC.ACCS.ZS` — Access to electricity (% of population)
  - `EG.ELC.ACCS.UR.ZS` — Access to electricity, urban (% of urban population)
  - `EG.ELC.ACCS.RU.ZS` — Access to electricity, rural (% of rural population)
  - `EG.USE.ELEC.KH.PC` — Electric power consumption (kWh per capita)
  - `EG.ELC.LOSS.ZS` — Electric power transmission and distribution losses (% of output)
- **Licence:** CC BY 4.0.
- **Handling:** API JSON kept in `data/raw/wdi_*.json`. `build_datasets.py` pivots to a country-year panel and computes `urban_rural_gap = access_urban − access_rural`.
- **Revision note:** the rural series is revision-noisy year to year (e.g. Nigeria's rural access jumps around). The peer benchmark therefore uses a **2022–2024 average** rather than a single latest year. The trend figure still plots annual values.

## 2. DHS Program — Nigeria household electricity access

- **API:** `https://api.dhsprogram.com/rest/dhs/data`
- **Indicator:** `HC_ELEC_H_ELC` — "Households with electricity" (% of households).
- **Surveys:** `NG2018DHS` and `NG2024DHS`.
- **Breakdown:** `subnational` returns 43 records per survey — 37 states/FCT plus 6 geopolitical zones. Zone rows carry no `..` prefix and are dropped; state rows are labelled `..State` and stripped to the state name.
- **Result:** 37 states/FCT in each survey, with identical names, so the 2018→2024 join is exact (no fuzzy matching).
- **National totals:** a separate national query returns `CharacteristicLabel = Total`. National access: 2018 = 59.4%, 2024 = 55.2%.
- **Definitions:** "households with electricity" includes any electricity source (grid or off-grid) as reported by the household. It is **not** a reliability measure and is not directly comparable with WDI's modelled access series.
- **Licence/terms:** DHS data are publicly available under the DHS Program terms of use.

## 3. ESMAP Multi-Tier Framework (MTF) — North-West Nigeria

- **Source:** World Bank / ESMAP (2020), *Beyond Connections: Nigeria — Energy Access Diagnostic Report Based on the Multi-Tier Framework*.
- **Coverage:** North-West geopolitical zone — Kaduna, Kano, Katsina, Kebbi, Jigawa, Sokoto, Zamfara.
- **Fieldwork:** September 2017 – March 2018; **3,668** households interviewed.
- **Why a reference file:** the raw `.dta` microdata on energydata.info sits behind a Cloudflare challenge. The headline reliability and coping values are transcribed into `data/reference/mtf_northwest_report_values.csv`, with the source figure/section recorded in the `source` column. This keeps the numbers auditable without redistributing microdata.
- **Key values used:**
  - 94% of grid-connected households face frequent unpredictable outages; average outage duration ~40 hours/month.
  - ~25% of households receive under 8 hours of supply a day.
  - Backup lighting: candles used by 60.2% (urban) / 85.4% (rural); generators used by 16.3% (urban).
  - Backup lighting spending: 8% of monthly household spending overall; 4.5% urban, 13.3% rural.
  - 18.2% of grid-connected households spend more than 5% of their budget on electricity.
  - 2018 tariff: ₦4/kWh for the first 50 kWh; ₦22.5/kWh (KEDCO) to ₦26.4/kWh (Kaduna Electric) above 50 kWh.
- **Licence:** CC BY 4.0.
- **Caveat:** zonal and dated. Do not treat it as a national reliability series or as current (post-2023 subsidy removal) behaviour.

## 4. Cost inputs — fuel prices and grid tariff

- **Fuel prices:** NBS *Premium Motor Spirit (Petrol) Price Watch* and *Automotive Gas Oil (Diesel) Price Watch*, **May 2026**.
  - Petrol: ₦1,596.25 per litre (national average).
  - Diesel: ₦3,277.47 per litre (national average).
- **Grid tariff:** NERC Band A end-user tariff, **₦209.50/kWh**, frozen since July 2024 (still the reference rate in NERC-regulated states in 2026).
- **Generator assumptions** (in `src/selfgen_cost.py`): petrol 0.50 L/kWh, diesel 0.32 L/kWh; maintenance 15% / 20% of fuel; capex ₦300,000 (1 kVA petrol, 5-year life) and ₦4,500,000 (10 kVA diesel, 8-year life). These are scenario values, not measured equipment data.

## Derived files

| File | Description |
|---|---|
| `processed/national_access_peers.csv` | Country-year panel of all five WDI indicators and the urban–rural gap. |
| `processed/peer_benchmark.csv` | 2022–2024 average per country plus `latest_year` and gap. |
| `processed/state_access.csv` | 37 states/FCT: `access_2018`, `access_2024`, `change_pp`, sorted by 2024 access. |
| `processed/national_access_dhs.csv` | DHS national totals for 2018 and 2024. |
| `processed/mtf_reliability.csv` | Typed copy of the MTF reference values. |
| `outputs/selfgen_cost_components.csv` | Fuel / maintenance / capital / levelised ₦/kWh per generator. |
| `outputs/cost_comparison.csv` | Grid vs generator cost and multiple of Band A. |
| `outputs/fuel_sensitivity.csv` | Variable ₦/kWh across petrol and diesel price ranges. |
| `outputs/backup_burden.csv` | Monthly/annual backup cost and grid premium by load profile. |
| `outputs/selfgen_summary.json` | Headline cost-model parameters and results. |

## Reproducibility

WDI and DHS are live public APIs; values can change if the providers revise series. Re-running `src/fetch_data.py` refreshes the cache. Cost outputs depend only on the constants in `src/selfgen_cost.py` and the MTF reference file.
