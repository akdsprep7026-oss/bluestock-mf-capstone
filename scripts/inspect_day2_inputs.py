"""Optional diagnostic: display column types, null counts and dimensions of supplied source CSVs."""
from pathlib import Path
import pandas as pd

for file in sorted((Path(__file__).resolve().parents[1] / "data/raw").glob("*.csv")):
    try:
        df = pd.read_csv(file, low_memory=False)

        print("\n" + "=" * 70)
        print("FILE:", file.name)
        print("ROWS:", len(df))
        print("COLUMNS:", len(df.columns))
        print("COLUMN NAMES:", list(df.columns))
        print("DATA TYPES:")
        print(df.dtypes.to_string())
        print("MISSING VALUES:")
        print(df.isna().sum().to_string())

    except Exception as e:
        print(f"ERROR reading {file.name}: {e}")
