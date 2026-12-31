"""Optional network diagnostic: search the external scheme directory; do not use unverified codes in the analytical pipeline."""
import requests
import time

url = "https://api.mfapi.in/mf"

funds = {
    "HDFC Top 100": ["HDFC Top 100"],
    "SBI Bluechip": ["SBI Bluechip", "SBI Large Cap"],
    "ICICI Bluechip": ["ICICI Prudential Bluechip", "ICICI Prudential Large Cap"],
    "Nippon Large Cap": ["Nippon India Large Cap"],
    "Axis Bluechip": ["Axis Bluechip", "Axis Large Cap"],
    "Kotak Bluechip": ["Kotak Bluechip", "Kotak Large Cap"]
}

all_schemes = []
offset = 0
limit = 1000

print("Downloading scheme directory...")

while True:
    response = requests.get(
        url,
        params={"limit": limit, "offset": offset},
        timeout=60
    )
    response.raise_for_status()

    batch = response.json()

    if not isinstance(batch, list) or not batch:
        break

    all_schemes.extend(batch)

    print("Records retrieved:", len(all_schemes))

    if len(batch) < limit:
        break

    offset += limit
    time.sleep(0.3)

print("\nTOTAL SCHEMES:", len(all_schemes))

print("\n" + "=" * 75)

for fund, keywords in funds.items():

    print("\nFUND:", fund)
    matches = []

    for item in all_schemes:
        name = item.get("schemeName", "")

        if any(k.lower() in name.lower() for k in keywords):
            if "growth" in name.lower():
                matches.append(item)

    for item in matches:
        print(
            item.get("schemeCode"),
            "|",
            item.get("schemeName")
        )

    if not matches:
        print("No Growth-plan matches found.")

print("\nSCHEME DIRECTORY SEARCH COMPLETED")
