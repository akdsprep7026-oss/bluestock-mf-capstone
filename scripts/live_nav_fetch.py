"""Download historical mutual-fund NAV data from the mfapi.in public API.

Run: python scripts/live_nav_fetch.py
Output: data/raw/live_nav_<AMFI_CODE>.csv for each requested scheme.
"""
from __future__ import annotations

from pathlib import Path
import sys
import requests
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# HDFC Top 100 plus the five schemes named in the Bluestock capstone brief.
SCHEMES = {
    125497: "HDFC Top 100",
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def fetch_scheme_nav(amfi_code: int) -> pd.DataFrame:
    url = f"https://api.mfapi.in/mf/{amfi_code}"
    response = requests.get(
        url,
        headers={"User-Agent": "Bluestock-MF-Analytics-Intern-Project/1.0"},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Unexpected API response: expected a JSON object with a data list")
    if not payload["data"]:
        raise ValueError("API returned no NAV records")

    df = pd.DataFrame(payload["data"])
    required = {"date", "nav"}
    if not required.issubset(df.columns):
        raise ValueError(f"API response is missing required fields: {required - set(df.columns)}")

    # mfapi.in commonly returns dates in DD-MM-YYYY format.
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df["amfi_code"] = amfi_code
    df = df[["amfi_code", "date", "nav"]].dropna(subset=["date", "nav"])
    df = df.sort_values("date").drop_duplicates(subset=["amfi_code", "date"])

    if df.empty:
        raise ValueError("No valid NAV records remained after parsing dates and values")
    if (df["nav"] <= 0).any():
        raise ValueError("Found NAV values <= 0; inspect the API response before using the data")
    return df


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    failures = []
    for code, name in SCHEMES.items():
        try:
            df = fetch_scheme_nav(code)
            output = RAW_DIR / f"live_nav_{code}.csv"
            df.to_csv(output, index=False, date_format="%Y-%m-%d")
            print(f"[OK] {name} ({code}): saved {len(df):,} rows -> {output}")
        except (requests.RequestException, ValueError, KeyError) as exc:
            failures.append((code, name, str(exc)))
            print(f"[FAILED] {name} ({code}): {exc}")

    if failures:
        print("\nSome API downloads failed. Retry later and keep the error details for your mentor.")
        return 1
    print("\nAll six requested schemes were downloaded successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
