# Nigeria's Power Reliability Story

How reliable is electricity across Nigeria, who is still waiting for a connection, and what does the grid's unreliability cost households and firms that fall back on generators?

This project combines national and regional access data (World Bank WDI), a state-by-state household electricity series (DHS 2018 vs 2024), and the ESMAP Multi-Tier Framework survey of North-West Nigeria, then prices the cost of self-generation against the grid.

---

## Problem

**Question.** How reliable is electricity across Nigerian states, and what does self-generation cost households and firms?

Nigeria's headline "access to electricity" number hides three things that matter to households and businesses:

1. **Where** the unconnected live (urban vs rural, state by state).
2. **How reliable** the supply is for those who are connected.
3. **What coping costs** — generator fuel, maintenance and equipment — when the grid fails.

The analysis separates those three questions instead of collapsing them into a single access percentage.

## Data

| Source | What it provides | Coverage | Access |
|---|---|---|---|
| **World Bank WDI API** | Access to electricity (total/urban/rural), electric power consumption per capita, T&D losses | 9 countries, 2000–2024 | Open API, CC BY 4.0 |
| **DHS Program API** | Households with electricity, by state (`HC_ELEC_H_ELC`) | 37 states + FCT, 2018 and 2024 | Open API |
| **ESMAP Multi-Tier Framework (MTF)** | Outage frequency/duration, hours of supply, backup sources, backup spending | North-West Nigeria (7 states), 3,668 households, 2017/18 | Report values, CC BY 4.0 |
| **NBS Price Watch (May 2026)** | Petrol and diesel retail prices | National average | Published PDF |
| **NERC tariff order** | Band A end-user tariff (₦209.50/kWh) | National (NERC-regulated states) | Published order |

The MTF microdata is the ideal reliability source but is only collected for **North-West Nigeria**, so reliability is presented as a zonal case study while access is mapped for all 37 states. Method and caveats are in [data/README.md](data/README.md).

## Approach

1. **Fetch** the WDI panel (9 countries), DHS state series (2018, 2024), and national totals with `src/fetch_data.py`.
2. **Build** a country-year panel, a 2022–24 peer benchmark (3-year average to smooth revisions), and a 37-state access table with `src/build_datasets.py`.
3. **Price self-generation** with a transparent levelised-cost model — fuel + maintenance + amortised capital — using the MTF outage duration (40 hours/month) to size household and firm backup demand (`src/selfgen_cost.py`).
4. **Visualise** access trends, the urban–rural gap, the state ranking, the self-generation premium, and the North-West reliability burden (`src/make_figures.py`).

**Cost assumptions (2026 scenario):** petrol ₦1,596.25/L and diesel ₦3,277.47/L (NBS, May 2026); petrol generator 0.50 L/kWh, diesel 0.32 L/kWh; maintenance 15–20%; capital costs amortised at reference utilisation. Every assumption is exposed in `src/selfgen_cost.py` so it can be replaced with real equipment data.

## Headline findings

### 1. Nigeria has the lowest access and the widest urban–rural gap in the peer set

Recent 3-year average (2022–24), World Bank WDI:

| Country | Access (total) | Urban | Rural | Urban–rural gap |
|---|---:|---:|---:|---:|
| Vietnam | 99.9% | 100.0% | 99.9% | 0.1 pp |
| India | 99.5% | 100.0% | 99.4% | 0.6 pp |
| Ghana | 88.8% | 97.0% | 77.3% | 19.7 pp |
| South Africa | 88.1% | 91.8% | 91.2% | 0.6 pp |
| Kenya | 76.4% | 97.4% | 67.8% | 29.6 pp |
| Senegal | 75.0% | 96.1% | 55.7% | 40.4 pp |
| Côte d'Ivoire | 71.9% | 94.4% | 47.0% | 47.4 pp |
| **Nigeria** | **61.4%** | **86.5%** | **27.8%** | **58.7 pp** |

Nigeria's roughly 86% urban access looks middle-income; its 28% rural access does not. The **59-point urban–rural gap** is the widest of the nine countries.

![Access trend](reports/figures/access_trend_peers.png)

### 2. The headline access gain is mostly urbanisation, not rural connection

Between 2000 and 2024, Nigeria's total access rose from **43% to 63%**, but access *within* urban and rural areas barely moved (urban ~84% → 86%; rural ~22% → 24%). Total access rose mainly because more people live in urban areas — a warning against reading the headline as rural progress.

![Urban-rural gap](reports/figures/urban_rural_gap.png)

### 3. State access is stagnating and diverging (DHS 2018 → 2024)

Household survey access fell from **59.4% (2018) to 55.2% (2024)**. Across the 37 states, **18 improved and 18 declined**; the average change was **−1.8 pp**.

- **Highest access (2024):** Lagos 94.8%, Osun 90.6%, Edo 88.4%, FCT 86.4%.
- **Lowest access (2024):** Jigawa 15.9%, Kebbi 18.8%, Sokoto 21.8%, Taraba 23.1%, Borno 23.8%.
- **Largest gains:** Edo +18.3 pp, Osun +12.7 pp, FCT +5.6 pp.
- **Largest declines:** Borno −18.8 pp, Kebbi −14.0 pp, Sokoto −9.8 pp.

The divide is now as much **state vs state** as urban vs rural: the North-West and North-East sit far below the southern and FCT leaders.

![State access](reports/figures/state_access_2018_vs_2024.png)

### 4. For connected households, supply is the problem — and coping is expensive

The ESMAP MTF survey of North-West Nigeria (3,668 households) shows what "connected" really means:

- **94%** of grid-connected households face frequent, unpredictable outages; most get **3–14 interruptions a week**, and the **average outage lasts 40 hours a month**.
- About **1 in 4** households receive **less than 8 hours of electricity a day**.
- **60% of urban and 85% of rural** grid-connected households use candles as backup lighting; **16% of urban** households run a generator for backup.
- Spending on **backup lighting alone** absorbs **8% of monthly household spending** — **13.3% in rural areas** vs **4.5% in urban** areas. **18.2%** of grid-connected households spend more than 5% of their budget on electricity.

![MTF reliability](reports/figures/mtf_reliability.png)

### 5. Self-generation costs roughly 6–8× the Band A grid tariff

At May 2026 fuel prices:

| Option | ₦ per kWh | × Band A |
|---|---:|---:|
| Grid — Band A tariff | 209.50 | 1.0× |
| Grid — 2018 North-West tariff (above 50 kWh) | 22.50 | 0.1× |
| Petrol generator (1 kVA, levelised) | **1,275** | **6.1×** |
| Diesel generator (10 kVA, levelised) | **1,649** | **7.9×** |

The **variable** cost alone — fuel plus maintenance, before equipment — is **₦918/kWh for petrol** and **₦1,259/kWh for diesel**. Small petrol generators are inefficient at partial load, so the real cost is even higher than a nameplate calculation suggests.

![Self-generation cost](reports/figures/selfgen_cost_vs_grid.png)

### 6. What that means per month and per year

Applying the MTF 40-hour monthly outage to representative loads:

| Profile | Backup kWh/month | Levelised ₦/kWh | Annual cost | Premium vs grid |
|---|---:|---:|---:|---:|
| Household — lighting & phones (0.15 kW) | 6 | 1,751 | ₦126,000 | ₦111,000 |
| Household — lights, fan, TV (0.35 kW) | 14 | 1,275 | ₦214,000 | ₦179,000 |
| Household — full essentials (0.60 kW) | 24 | 1,126 | ₦324,000 | ₦264,000 |
| Small firm / shop (3 kW, diesel) | 120 | 1,649 | ₦2.37m | ₦2.07m |

Low-utilisation backup is the most expensive per kWh because the generator's capital cost is spread over very few hours. A small shop can spend **over ₦2 million a year more** on self-generated power than the same units would cost on Band A — before counting downtime and lost sales.

![Fuel sensitivity](reports/figures/fuel_sensitivity.png)

## Recommendation

1. **Target last-mile rural access, not just the headline.** Rural access (27.8%) is the binding constraint; the 59-point gap is the widest in the peer group and is concentrated in the North-West and North-East.
2. **Treat reliability as part of access.** A connection that delivers under 8 hours a day is not the same product as a Band A supply. Fund reliability (and enforce Band A service commitments) alongside new connections.
3. **Price the backup premium into electrification choices.** At 6–8× the grid tariff, self-generation is a large, regressive tax on connected households and small firms. Solar-hybrid mini-grids and rooftop solar are likely cheaper than diesel backup at these fuel prices — a case for accelerating off-grid and hybrid solutions.
4. **Measure both access and reliability.** WDI (62.5%) and DHS (55.2%) disagree on 2024 access because they use different methods; publish a harmonised national series and collect outage data outside the North-West.

## Limitations

- **Reliability is a zonal case study.** The MTF covers only the North-West (7 states, 2017/18). It predates the 2023 fuel-subsidy removal and cannot be read as a national reliability series.
- **Access ≠ reliability.** DHS measures household electricity access, not hours of supply or outage frequency; no open, state-level outage series exists here.
- **Two access estimates disagree.** WDI is a modelled estimate (62.5% in 2024); DHS is a household survey (55.2%). Differences reflect definitions, timing and method, not a single "true" number.
- **Costs are a scenario, not a measurement.** Generator efficiency, capex, lifetime, maintenance and utilisation are assumptions; fuel prices are volatile (petrol and diesel moved sharply through 2025–26).
- **Recall and urban bias** affect survey-based outage and spending estimates; grid statistics are often incomplete.
- **Descriptive, not causal.** The project shows patterns and costs, not causal effects of reforms.

## Project structure

```
Nigeria-Power-Reliability-Story/
├── README.md
├── requirements.txt
├── .gitignore
├── .gitattributes
├── data/
│   ├── README.md
│   ├── raw/                         # API caches (gitignored)
│   ├── reference/
│   │   └── mtf_northwest_report_values.csv
│   └── processed/
│       ├── national_access_peers.csv
│       ├── peer_benchmark.csv
│       ├── state_access.csv
│       ├── national_access_dhs.csv
│       └── mtf_reliability.csv
├── src/
│   ├── fetch_data.py                # WDI + DHS API pulls
│   ├── build_datasets.py            # panel, benchmark, state table, MTF tidy
│   ├── selfgen_cost.py              # levelised cost + sensitivity + burden
│   └── make_figures.py              # 6 figures
├── outputs/
│   ├── selfgen_summary.json
│   ├── selfgen_cost_components.csv
│   ├── cost_comparison.csv
│   ├── fuel_sensitivity.csv
│   └── backup_burden.csv
└── reports/
    ├── memo.md
    └── figures/
        ├── access_trend_peers.png
        ├── urban_rural_gap.png
        ├── state_access_2018_vs_2024.png
        ├── selfgen_cost_vs_grid.png
        ├── fuel_sensitivity.png
        └── mtf_reliability.png
```

## Reproduce

```bash
pip install -r requirements.txt

python src/fetch_data.py       # pulls WDI + DHS data into data/raw/
python src/build_datasets.py   # builds clean panels in data/processed/
python src/selfgen_cost.py     # cost model -> outputs/
python src/make_figures.py     # figures -> reports/figures/
```

Runs on CPU; no API keys needed. WDI and DHS are public APIs. Outputs are deterministic given the current API snapshot.

## Sources

- World Bank, *World Development Indicators* — NY/EG access and consumption indicators (CC BY 4.0).
- ICF, *Nigeria Demographic and Health Survey 2018 and 2024* — household electricity indicator `HC_ELEC_H_ELC`, via the DHS Program API.
- ESMAP / World Bank (2020), *Beyond Connections: Nigeria — Energy Access Diagnostic Report Based on the Multi-Tier Framework* (North-West zone; CC BY 4.0).
- National Bureau of Statistics, *Premium Motor Spirit and Automotive Gas Oil Price Watch*, May 2026.
- Nigerian Electricity Regulatory Commission (NERC), Band A tariff order (₦209.50/kWh, effective July 2024).

Read the [memo](reports/memo.md) for the decision summary and the [data notes](data/README.md) for definitions and transformations.
