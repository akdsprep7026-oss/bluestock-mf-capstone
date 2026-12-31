"""Optional network diagnostic: search for ICICI scheme names and candidate codes."""
import requests

queries = [
    "ICICI Prudential Bluechip",
    "ICICI Prudential Large Cap"
]

for query in queries:
    print("\nSEARCH:", query)

    url = "https://api.mfapi.in/mf/search"

    try:
        response = requests.get(
            url,
            params={"q": query},
            timeout=30
        )
        response.raise_for_status()

        results = response.json()

        if isinstance(results, dict):
            results = results.get("data", [])

        for item in results:
            code = item.get("schemeCode")
            name = item.get("schemeName")

            print(f"{code} | {name}")

    except Exception as error:
        print("Search error:", error)
