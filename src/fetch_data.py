from __future__ import annotations

import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

COUNTRIES = ["NGA", "GHA", "CIV", "SEN", "KEN", "ZAF", "EGY", "IND", "VNM"]
INDICATORS = {
    "EG.ELC.ACCS.ZS": "access_total",
    "EG.ELC.ACCS.UR.ZS": "access_urban",
    "EG.ELC.ACCS.RU.ZS": "access_rural",
    "EG.USE.ELEC.KH.PC": "consumption_kwh_pc",
    "EG.ELC.LOSS.ZS": "td_losses_pct",
}
DHS_INDICATOR = "HC_ELEC_H_ELC"
DHS_SURVEYS = {"NG2018DHS": 2018, "NG2024DHS": 2024}


def get_json(url: str, retries: int = 4) -> object:
    """GET a JSON endpoint with a small linear backoff."""
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            request = Request(url, headers={"User-Agent": "30-days-of-data/1.0"})
            with urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:  # noqa: BLE001 - retry on any transient error
            last_error = error
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}") from last_error


def fetch_wdi() -> None:
    codes = ";".join(COUNTRIES)
    for indicator in INDICATORS:
        url = (
            f"https://api.worldbank.org/v2/country/{codes}/indicator/{indicator}"
            f"?format=json&date=2000:2024&per_page=5000"
        )
        payload = get_json(url)
        target = RAW / f"wdi_{indicator}.json"
        target.write_text(json.dumps(payload), encoding="utf-8")
        rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        non_null = sum(1 for row in rows if row.get("value") is not None)
        print(f"WDI {indicator}: {non_null} non-null observations -> {target.name}")


def fetch_dhs() -> None:
    for survey_id, year in DHS_SURVEYS.items():
        national_url = (
            "https://api.dhsprogram.com/rest/dhs/data"
            f"?indicatorIds={DHS_INDICATOR}&surveyIds={survey_id}&f=json&perpage=100"
        )
        subnational_url = national_url.replace("&f=json", "&breakdown=subnational&f=json")
        subnational_url = subnational_url.replace("perpage=100", "perpage=200")

        national = get_json(national_url)
        subnational = get_json(subnational_url)

        nat_path = RAW / f"dhs_{DHS_INDICATOR}_{year}_national.json"
        sub_path = RAW / f"dhs_{DHS_INDICATOR}_{year}_subnational.json"
        nat_path.write_text(json.dumps(national), encoding="utf-8")
        sub_path.write_text(json.dumps(subnational), encoding="utf-8")

        states = [
            row for row in subnational.get("Data", [])
            if str(row.get("CharacteristicLabel", "")).startswith("..")
        ]
        print(f"DHS {survey_id}: {len(states)} state records -> {sub_path.name}")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    fetch_wdi()
    fetch_dhs()


if __name__ == "__main__":
    main()
