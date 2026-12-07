from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REFERENCE = ROOT / "data" / "reference"

INDICATORS = {
    "EG.ELC.ACCS.ZS": "access_total",
    "EG.ELC.ACCS.UR.ZS": "access_urban",
    "EG.ELC.ACCS.RU.ZS": "access_rural",
    "EG.USE.ELEC.KH.PC": "consumption_kwh_pc",
    "EG.ELC.LOSS.ZS": "td_losses_pct",
}
DHS_INDICATOR = "HC_ELEC_H_ELC"
DHS_YEARS = [2018, 2024]
COUNTRY_NAMES = {
    "NGA": "Nigeria",
    "GHA": "Ghana",
    "CIV": "Cote d'Ivoire",
    "SEN": "Senegal",
    "KEN": "Kenya",
    "ZAF": "South Africa",
    "EGY": "Egypt",
    "IND": "India",
    "VNM": "Vietnam",
}


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def build_wdi_panel() -> pd.DataFrame:
    panel: pd.DataFrame | None = None
    for indicator, column in INDICATORS.items():
        payload = read_json(RAW / f"wdi_{indicator}.json")
        rows = payload[1]
        frame = pd.DataFrame(
            {
                "iso3": [row["countryiso3code"] for row in rows],
                "year": pd.to_numeric([row["date"] for row in rows]),
                "value": pd.to_numeric([row["value"] for row in rows], errors="coerce"),
            }
        ).dropna(subset=["value"])
        frame = frame.rename(columns={"value": column})
        panel = frame if panel is None else panel.merge(frame, on=["iso3", "year"], how="outer")

    assert panel is not None
    panel["year"] = panel["year"].astype(int)
    panel["country"] = panel["iso3"].map(COUNTRY_NAMES)
    panel["urban_rural_gap"] = panel["access_urban"] - panel["access_rural"]
    panel = panel.sort_values(["country", "year"]).reset_index(drop=True)
    ordered = ["iso3", "country", "year"] + list(INDICATORS.values()) + ["urban_rural_gap"]
    panel = panel[ordered]
    panel.to_csv(PROCESSED / "national_access_peers.csv", index=False)
    return panel


def build_peer_benchmark(panel: pd.DataFrame) -> pd.DataFrame:
    """Recent 3-year average per country (smooths annual revisions)."""
    indicators = ["access_total", "access_urban", "access_rural",
                  "consumption_kwh_pc", "td_losses_pct"]
    rows = []
    for country, group in panel.groupby("country"):
        group = group.sort_values("year")
        record = {"country": country}
        latest_year = 0
        for column in indicators:
            series = group.dropna(subset=[column])
            record[column] = round(float(series[column].tail(3).mean()), 2)
            if len(series):
                latest_year = max(latest_year, int(series["year"].max()))
        record["latest_year"] = latest_year
        record["urban_rural_gap"] = round(record["access_urban"] - record["access_rural"], 2)
        rows.append(record)
    frame = pd.DataFrame(rows).sort_values("access_total", ascending=False)
    frame.to_csv(PROCESSED / "peer_benchmark.csv", index=False)
    return frame


def build_dhs_states() -> pd.DataFrame:
    by_year: dict[int, dict[str, float]] = {}
    for year in DHS_YEARS:
        payload = read_json(RAW / f"dhs_{DHS_INDICATOR}_{year}_subnational.json")
        values: dict[str, float] = {}
        for row in payload["Data"]:
            label = str(row.get("CharacteristicLabel", ""))
            if not label.startswith(".."):
                continue
            state = label.replace("..", "").strip()
            values[state] = float(row["Value"])
        by_year[year] = values

    states = sorted(set(by_year[2018]) & set(by_year[2024]))
    frame = pd.DataFrame({"state": states})
    frame["access_2018"] = frame["state"].map(by_year[2018])
    frame["access_2024"] = frame["state"].map(by_year[2024])
    frame["change_pp"] = frame["access_2024"] - frame["access_2018"]
    frame = frame.sort_values("access_2024").reset_index(drop=True)
    frame.to_csv(PROCESSED / "state_access.csv", index=False)

    assert len(frame) == 37, f"expected 37 states, found {len(frame)}"
    assert frame[["access_2018", "access_2024"]].notna().all().all()
    return frame


def build_dhs_national() -> pd.DataFrame:
    rows = []
    for year in DHS_YEARS:
        payload = read_json(RAW / f"dhs_{DHS_INDICATOR}_{year}_national.json")
        total = next(
            row for row in payload["Data"]
            if str(row.get("CharacteristicLabel", "")).strip().lower() == "total"
        )
        rows.append({"year": year, "access_total": float(total["Value"])})
    frame = pd.DataFrame(rows).sort_values("year")
    frame.to_csv(PROCESSED / "national_access_dhs.csv", index=False)
    return frame


def build_mtf_reference() -> pd.DataFrame:
    frame = pd.read_csv(REFERENCE / "mtf_northwest_report_values.csv")
    frame["overall"] = pd.to_numeric(frame["overall"], errors="coerce")
    frame["urban"] = pd.to_numeric(frame["urban"], errors="coerce")
    frame["rural"] = pd.to_numeric(frame["rural"], errors="coerce")
    frame.to_csv(PROCESSED / "mtf_reliability.csv", index=False)
    return frame


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    panel = build_wdi_panel()
    benchmark = build_peer_benchmark(panel)
    states = build_dhs_states()
    national = build_dhs_national()
    mtf = build_mtf_reference()

    nigeria = panel[panel["iso3"] == "NGA"].dropna(subset=["access_total"])
    latest = nigeria.iloc[-1]
    print(f"WDI panel: {panel['iso3'].nunique()} countries x {panel['year'].nunique()} years")
    print(f"Nigeria WDI access {int(latest['year'])}: {latest['access_total']:.1f}% "
          f"(urban {latest['access_urban']:.1f}, rural {latest['access_rural']:.1f})")
    print(f"DHS national: {dict(zip(national['year'], national['access_total']))}")
    print(f"DHS states: {len(states)}; largest gain "
          f"{states.loc[states['change_pp'].idxmax(), 'state']} "
          f"({states['change_pp'].max():+.1f} pp)")
    print(f"MTF reference rows: {len(mtf)}")


if __name__ == "__main__":
    main()
