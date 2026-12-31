"""Historical assignment screener; not personal investment advice."""
from pathlib import Path
import argparse
import pandas as pd

def recommend(risk_appetite, project_root=None):
    """Rank up to three exact-grade funds by historical Sharpe ratio."""
    root = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
    risk = risk_appetite.strip().title()
    if risk not in {"Low", "Moderate", "High"}:
        raise ValueError("Risk appetite must be Low, Moderate or High.")
    score = pd.read_csv(root / "data/processed/fund_scorecard.csv")
    perf = pd.read_csv(root / "data/processed/07_scheme_performance.csv")
    df = score.merge(perf[["amfi_code", "risk_grade"]], on="amfi_code", validate="one_to_one")
    # Exact grade matches; Moderately High and Very High are not silently included.
    return (df[df.risk_grade.eq(risk)]
            .sort_values(["sharpe_ratio","amfi_code"],ascending=[False,True])
            .head(3)[["amfi_code","scheme_name","risk_grade","sharpe_ratio"]]
            .reset_index(drop=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Historical fund ranking exercise")
    parser.add_argument("risk", nargs="?", choices=["Low","Moderate","High"])
    args = parser.parse_args()
    risk = args.risk or input("Enter risk appetite (Low / Moderate / High): ")
    print("Historical assignment screening only; not a personal investment recommendation.")
    print(recommend(risk).round(4).to_string(index=False))
