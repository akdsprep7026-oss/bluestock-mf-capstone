"""Optional network diagnostic: search candidate scheme names and codes from the external directory."""
import requests
import time

queries = {
    "HDFC Top 100": ["HDFC Top 100"],
    "SBI Bluechip": ["SBI Bluechip", "SBI Blue Chip"],
    "ICICI Bluechip": [
        "ICICI Prudential Bluechip",
        "ICICI Prudential Large Cap"
    ],
    "Nippon Large Cap": ["Nippon India Large Cap"],
    "Axis Bluechip": ["Axis Bluechip", "Axis Large Cap"],
    "Kotak Bluechip": ["Kotak Bluechip"]
}

seen = set()

for fund, search_terms in queries.items():

    print("\n" + "=" * 75)
    print("FUND:", fund)
    print("=" * 75)

    for term in search_terms:

        try:
            response = requests.get(
                "https://api.mfapi.in/mf/search",
                params={"q": term},
                timeout=30
            )
            response.raise_for_status()

            results = response.json()

            for item in results:
                code = item.get("schemeCode")
                name = item.get("schemeName")

                key = (code, name)

                if key not in seen:
                    print(f"{code} | {name}")
                    seen.add(key)

        except Exception as error:
            print("Search error:", error)

        time.sleep(0.5)

print("\nSEARCH COMPLETED")
