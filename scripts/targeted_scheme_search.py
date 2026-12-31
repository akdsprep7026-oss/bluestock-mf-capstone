"""Optional network diagnostic: identify candidate scheme codes for the selected funds."""
import requests
import time

searches = {
    "HDFC": ["top 100"],
    "SBI": ["bluechip", "large cap"],
    "Kotak": ["bluechip", "large cap"]
}

for query, keywords in searches.items():

    print("\nSearching:", query)

    try:
        response = requests.get(
            "https://api.mfapi.in/mf/search",
            params={"q": query},
            timeout=30
        )

        if response.status_code == 429:
            print("Rate limited. Stop and retry later.")
            break

        response.raise_for_status()

        for item in response.json():
            name = item.get("schemeName", "")

            if any(word in name.lower() for word in keywords):
                print(
                    item.get("schemeCode"),
                    "|",
                    name
                )

    except requests.RequestException as error:
        print("Request failed:", error)
        break

    time.sleep(5)

print("\nTARGETED SEARCH FINISHED")
