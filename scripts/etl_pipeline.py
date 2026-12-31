"""Run the complete offline ETL from the ten source files through the SQLite checks."""
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    """Execute each ETL stage with the current Python interpreter; stop on failure."""
    for name in ("data_ingestion.py", "fund_master_analysis.py", "clean_day2_data.py",
                 "load_day2_database.py", "test_day2_queries.py"):
        print(f"[RUN] {name}", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / name)], cwd=ROOT, check=True)

if __name__ == "__main__":
    main()
