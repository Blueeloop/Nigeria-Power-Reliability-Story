from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

# --- Documented anchors -------------------------------------------------------
# NERC Band A end-user tariff (frozen since July 2024), naira per kWh.
GRID_TARIFF_BAND_A = 209.50
# Fuel prices: NBS Premium Motor Spirit / Automotive Gas Oil price watch, May 2026.
PETROL_PRICE_NGN_PER_L = 1596.25
DIESEL_PRICE_NGN_PER_L = 3277.47

# Generator assumptions (scenario - tune with your own equipment/prices).
TECHNOLOGIES = {
    "petrol_1kva": {
        "label": "Petrol generator (1 kVA)",
        "fuel": "petrol",
        "fuel_price": PETROL_PRICE_NGN_PER_L,
        "sfc_l_per_kwh": 0.50,
        "maintenance_fraction": 0.15,
        "capex_ngn": 300_000,
        "life_years": 5,
        "reference_load_kw": 0.35,
    },
    "diesel_10kva": {
        "label": "Diesel generator (10 kVA)",
        "fuel": "diesel",
        "fuel_price": DIESEL_PRICE_NGN_PER_L,
        "sfc_l_per_kwh": 0.32,
        "maintenance_fraction": 0.20,
        "capex_ngn": 4_500_000,
        "life_years": 8,
        "reference_load_kw": 3.0,
    },
}

PROFILES = [
    ("Household - lighting and phones", 0.15, "petrol_1kva"),
    ("Household - lights, fan, TV", 0.35, "petrol_1kva"),
    ("Household - full essentials", 0.60, "petrol_1kva"),
    ("Small firm or shop", 3.00, "diesel_10kva"),
]


def mtf_outage_hours() -> float:
    frame = pd.read_csv(PROCESSED / "mtf_reliability.csv")
    row = frame.loc[frame["metric"] == "average_outage_duration_hours_per_month"]
    return float(row["overall"].iloc[0])


def variable_cost(tech: dict) -> tuple[float, float]:
    fuel = tech["fuel_price"] * tech["sfc_l_per_kwh"]
    maintenance = fuel * tech["maintenance_fraction"]
    return fuel, maintenance


def build_cost_components(hours_per_month: float) -> tuple[pd.DataFrame, dict]:
    rows = []
    for key, tech in TECHNOLOGIES.items():
        annual_kwh = tech["reference_load_kw"] * hours_per_month * 12
        fuel, maintenance = variable_cost(tech)
        capital = tech["capex_ngn"] / (annual_kwh * tech["life_years"])
        levelized = fuel + maintenance + capital
        rows.append({
            "technology": key,
            "label": tech["label"],
            "fuel": tech["fuel"],
            "fuel_price_ngn_per_l": tech["fuel_price"],
            "sfc_l_per_kwh": tech["sfc_l_per_kwh"],
            "fuel_cost_per_kwh": round(fuel, 2),
            "maintenance_cost_per_kwh": round(maintenance, 2),
            "capital_cost_per_kwh": round(capital, 2),
            "levelized_cost_per_kwh": round(levelized, 2),
            "variable_cost_per_kwh": round(fuel + maintenance, 2),
            "reference_load_kw": tech["reference_load_kw"],
            "reference_annual_kwh": round(annual_kwh, 1),
            "capex_ngn": tech["capex_ngn"],
            "life_years": tech["life_years"],
        })
    frame = pd.DataFrame(rows)
    components = {row["technology"]: row for row in rows}
    return frame, components


def build_comparison(components: dict) -> pd.DataFrame:
    rows = [
        {
            "option": "Grid - Band A tariff",
            "cost_per_kwh": round(GRID_TARIFF_BAND_A, 2),
            "multiple_of_band_a": 1.0,
            "note": "NERC cost-reflective tariff, 20+ hours/day feeder",
        },
        {
            "option": "Grid - 2018 MTF tariff (above 50 kWh, KEDCO)",
            "cost_per_kwh": 22.5,
            "multiple_of_band_a": round(22.5 / GRID_TARIFF_BAND_A, 2),
            "note": "North-West tariff cited in the 2018 MTF report",
        },
    ]
    for key, row in components.items():
        levelized = row["levelized_cost_per_kwh"]
        rows.append({
            "option": row["label"],
            "cost_per_kwh": levelized,
            "multiple_of_band_a": round(levelized / GRID_TARIFF_BAND_A, 2),
            "note": "fuel + maintenance + capital, reference utilisation",
        })
    return pd.DataFrame(rows)


def build_sensitivity() -> pd.DataFrame:
    rows = []
    petrol = TECHNOLOGIES["petrol_1kva"]
    diesel = TECHNOLOGIES["diesel_10kva"]
    for price in range(1000, 2001, 100):
        fuel = price * petrol["sfc_l_per_kwh"]
        cost = fuel * (1 + petrol["maintenance_fraction"])
        rows.append({"fuel": "petrol", "price_ngn_per_l": price,
                     "variable_cost_per_kwh": round(cost, 2)})
    for price in range(1500, 3501, 250):
        fuel = price * diesel["sfc_l_per_kwh"]
        cost = fuel * (1 + diesel["maintenance_fraction"])
        rows.append({"fuel": "diesel", "price_ngn_per_l": price,
                     "variable_cost_per_kwh": round(cost, 2)})
    return pd.DataFrame(rows)


def build_backup_burden(hours_per_month: float) -> pd.DataFrame:
    rows = []
    for profile, load_kw, tech_key in PROFILES:
        tech = TECHNOLOGIES[tech_key]
        fuel, maintenance = variable_cost(tech)
        monthly_kwh = load_kw * hours_per_month
        annual_kwh = monthly_kwh * 12
        variable_annual = annual_kwh * (fuel + maintenance)
        capital_annual = tech["capex_ngn"] / tech["life_years"]
        levelized_annual = variable_annual + capital_annual
        grid_annual = annual_kwh * GRID_TARIFF_BAND_A
        levelized_per_kwh = levelized_annual / annual_kwh
        rows.append({
            "profile": profile,
            "generator": tech["label"],
            "load_kw": load_kw,
            "outage_hours_per_month": hours_per_month,
            "monthly_kwh": round(monthly_kwh, 1),
            "annual_kwh": round(annual_kwh, 1),
            "variable_cost_per_kwh": round(fuel + maintenance, 2),
            "levelized_cost_per_kwh": round(levelized_per_kwh, 2),
            "monthly_variable_cost_ngn": round(variable_annual / 12, 0),
            "annual_variable_cost_ngn": round(variable_annual, 0),
            "annual_levelized_cost_ngn": round(levelized_annual, 0),
            "annual_grid_cost_ngn": round(grid_annual, 0),
            "annual_backup_premium_ngn": round(levelized_annual - grid_annual, 0),
            "multiple_of_grid": round(levelized_per_kwh / GRID_TARIFF_BAND_A, 2),
        })
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hours = mtf_outage_hours()

    components, component_map = build_cost_components(hours)
    components.to_csv(OUT / "selfgen_cost_components.csv", index=False)

    comparison = build_comparison(component_map)
    comparison.to_csv(OUT / "cost_comparison.csv", index=False)

    sensitivity = build_sensitivity()
    sensitivity.to_csv(OUT / "fuel_sensitivity.csv", index=False)

    burden = build_backup_burden(hours)
    burden.to_csv(OUT / "backup_burden.csv", index=False)

    petrol = component_map["petrol_1kva"]
    diesel = component_map["diesel_10kva"]
    household = burden.iloc[1]
    firm = burden.iloc[-1]

    summary = {
        "grid_tariff_band_a_ngn_per_kwh": GRID_TARIFF_BAND_A,
        "petrol_price_ngn_per_l": PETROL_PRICE_NGN_PER_L,
        "diesel_price_ngn_per_l": DIESEL_PRICE_NGN_PER_L,
        "outage_hours_per_month_assumed": hours,
        "outage_source": "ESMAP Nigeria MTF 2018, North-West grid-connected households",
        "petrol_levelized_ngn_per_kwh": petrol["levelized_cost_per_kwh"],
        "petrol_variable_ngn_per_kwh": petrol["variable_cost_per_kwh"],
        "petrol_multiple_of_band_a": round(petrol["levelized_cost_per_kwh"] / GRID_TARIFF_BAND_A, 2),
        "diesel_levelized_ngn_per_kwh": diesel["levelized_cost_per_kwh"],
        "diesel_variable_ngn_per_kwh": diesel["variable_cost_per_kwh"],
        "diesel_multiple_of_band_a": round(diesel["levelized_cost_per_kwh"] / GRID_TARIFF_BAND_A, 2),
        "household_reference_profile": household["profile"],
        "household_monthly_kwh": household["monthly_kwh"],
        "household_annual_premium_ngn": household["annual_backup_premium_ngn"],
        "firm_reference_profile": firm["profile"],
        "firm_monthly_kwh": firm["monthly_kwh"],
        "firm_annual_premium_ngn": firm["annual_backup_premium_ngn"],
        "notes": [
            "Fuel prices are NBS May 2026 national averages; generator efficiency and capex are scenario assumptions.",
            "The outage duration (40 h/month) is a North-West MTF benchmark applied illustratively to household and firm loading.",
            "Levelised cost depends heavily on utilisation: low-use backup equipment carries high capital cost per kWh.",
        ],
    }
    (OUT / "selfgen_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Self-generation cost (NGN/kWh):")
    print(comparison.to_string(index=False))
    print("\nBackup burden:")
    print(burden[["profile", "monthly_kwh", "levelized_cost_per_kwh",
                  "annual_levelized_cost_ngn", "annual_backup_premium_ngn"]].to_string(index=False))


if __name__ == "__main__":
    main()
