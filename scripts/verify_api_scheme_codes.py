"""Optional external API identity and scheme-code audit; no output is merged into supplied data."""
import requests
import pandas as pd
import time

schemes = {
    "HDFC Top 100": "125497",
    "SBI Bluechip": "119551",
    "ICICI Bluechip": "120503",
    "Nippon Large Cap": "118632",
    "Axis Bluechip": "119092",
    "Kotak Bluechip": "120841"
}

print("=" * 65)
print("MUTUAL FUND API SCHEME VERIFICATION")
print("=" * 65)

for expected_name, code in schemes.items():

    try:
        url = f"https://api.mfapi.in/mf/{code}"

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        payload = response.json()
        meta = payload.get("meta", {})
        data = pd.DataFrame(payload.get("data", []))

        nav = pd.to_numeric(data.get("nav"), errors="coerce")

        invalid = int((nav.isna() | (nav <= 0)).sum())

        print(f"\nRequested: {expected_name}")
        print(f"Code: {code}")
        print(f"API returned: {meta.get('scheme_name', 'Unknown')}")
        print(f"Records: {len(data)}")
        print(f"Invalid NAV records: {invalid}")

    except Exception as error:
        print(f"\nFAILED: {expected_name} - {error}")

    time.sleep(1)

print("\n" + "=" * 65)
print("VERIFICATION COMPLETED")
print("=" * 65)
