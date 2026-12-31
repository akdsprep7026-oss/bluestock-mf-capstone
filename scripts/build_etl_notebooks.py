"""Create two executed, reproducible ETL evidence notebooks matching the rubric layout."""
import argparse
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
BOOT = """from pathlib import Path
import subprocess, sys
import pandas as pd
ROOT = Path.cwd().resolve()
if not (ROOT / "data/raw").is_dir():
    ROOT = ROOT.parent
assert (ROOT / "data/raw").is_dir(), "Open from repository root or notebooks/"
def run_script(name):
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / name)], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        print(result.stderr)
        result.check_returncode()
    print(result.stdout[-1500:])
"""
INGEST = [
("md", "# 01. Data ingestion\nLocate and profile all ten source datasets without modifying them. The project uses the supplied offline files; unverified live NAV candidates are quarantined."),
("code", BOOT),
("code", 'run_script("data_ingestion.py")\nrun_script("fund_master_analysis.py")'),
("code", """rows = []
for file in sorted((ROOT / "data/raw").glob("*.csv")):
    frame = pd.read_csv(file)
    rows.append({"dataset": file.name.split("-", 2)[-1], "rows": len(frame),
                 "columns": len(frame.columns), "missing": int(frame.isna().sum().sum()),
                 "duplicates": int(frame.duplicated().sum())})
summary = pd.DataFrame(rows)
assert len(summary) == 10
display(summary)
"""),
("md", "The raw inputs remain unchanged. Source profiling, identity and schema checks precede cleaning. See reports/day1_data_ingestion_report.txt and reports/fund_master_validation.txt.")]
CLEAN = [
("md", "# 02. Data cleaning and SQLite design\nNormalize numeric/text/date values, remove duplicates, validate NAV and transactions, expand calendar observations by fund, and flag the forward-filled rows. The SQLite database is local and reproducible from the schema."),
("code", BOOT),
("code", 'run_script("clean_day2_data.py")\nrun_script("load_day2_database.py")\nrun_script("test_day2_queries.py")'),
("code", """nav = pd.read_csv(ROOT / "data/processed/02_nav_history.csv", parse_dates=["date"])
assert not nav.duplicated(["amfi_code", "date"]).any()
assert nav.nav.gt(0).all()
display(nav.groupby("is_forward_filled").size().rename("rows"))
import sqlite3
with sqlite3.connect(ROOT / "data/db/bluestock_mf.db") as db:
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
    display(pd.DataFrame([(t, db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]) for t, in tables], columns=["table", "rows"]))
"""),
("md", "Forward-filled calendar dates are retained for continuity but excluded from return-based metrics. SQL schema and the ten queries are available in sql/.")]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", default="bluestock")
    args = parser.parse_args()
    for name, specs in [("01_data_ingestion", INGEST), ("02_data_cleaning", CLEAN)]:
        nb = nbf.v4.new_notebook()
        nb.cells = [nbf.v4.new_markdown_cell(s) if t == "md" else nbf.v4.new_code_cell(s) for t,s in specs]
        nb.metadata.kernelspec = {"display_name": "Python (Bluestock)", "language": "python", "name": args.kernel}
        NotebookClient(nb, timeout=900, kernel_name=args.kernel, resources={"metadata":{"path":str(ROOT)}}).execute()
        nbf.validate(nb)
        nbf.write(nb, ROOT / "notebooks" / (name + ".ipynb"))
        print(f"[OK] {name}.ipynb")
if __name__ == "__main__":
    main()
