"""Optional external API diagnostic for the ICICI-labelled source code; inspect invalid NAVs."""
import requests
import pandas as pd

url = "https://api.mfapi.in/mf/120503"

print("Checking ICICI Bluechip API...")

response = requests.get(url, timeout=30)
response.raise_for_status()

payload = response.json()

print("Scheme:", payload.get("meta", {}).get("scheme_name"))

df = pd.DataFrame(payload.get("data", []))
print("Total records:", len(df))

df["nav_numeric"] = pd.to_numeric(df["nav"], errors="coerce")

bad = df[df["nav_numeric"].isna() | (df["nav_numeric"] <= 0)]

print("Invalid records:", len(bad))

if not bad.empty:
    print("\nSuspicious records:")
    print(bad[["date", "nav"]].to_string(index=False))
else:
    print("No invalid NAV records found.")
