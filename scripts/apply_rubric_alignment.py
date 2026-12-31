"""Migrate existing Day 7 filenames and adjust the editable Power BI definition in place."""
from pathlib import Path
import hashlib
import subprocess
import sys
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
def migrate(old, new):
    """Move an existing artifact only if the target is not present."""
    source, dest = ROOT / old, ROOT / new
    if not source.exists():
        return
    if dest.exists():
        if source.read_bytes() != dest.read_bytes():
            raise FileExistsError(f"Both {old} and {new} exist with different contents. Keep a backup and resolve manually.")
        source.unlink()
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        source.rename(dest)
    print(f"[OK] {old} -> {new}")

def main():
    """Make a temporary PBIP backup, migrate paths and patch native visual definitions."""
    backup = Path(tempfile.mkdtemp(prefix="bluestock_pbip_backup_"))
    for name in ["mf_dashboard.Report", "mf_dashboard.SemanticModel"]:
        shutil.copytree(ROOT / "dashboard" / name, backup / name)
    print(f"Original editable Power BI definitions backed up: {backup}")
    migrate("bluestock_mf.db", "data/db/bluestock_mf.db")
    (ROOT / "data/db").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/db/.gitkeep").touch()
    for old, new in [("EDA_Analysis.ipynb", "03_eda_analysis.ipynb"),
                     ("Performance_Analytics.ipynb", "04_performance_analytics.ipynb"),
                     ("Advanced_Analytics.ipynb", "05_advanced_analytics.ipynb")]:
        migrate("notebooks/"+old, "notebooks/"+new)
    for name in ["Final_Report.pdf", "Bluestock_MF_Presentation.pptx"]:
        src, dest = ROOT / name, ROOT / "reports" / name
        if src.is_file() and dest.is_file():
            if hashlib.sha256(src.read_bytes()).digest() == hashlib.sha256(dest.read_bytes()).digest():
                src.unlink()
                print(f"[OK] Removed duplicate root copy: {name}")
            else:
                print(f"[REVIEW] Root copy differs from reports/{name}; not deleted.")
    subprocess.run([sys.executable, "scripts/align_powerbi_project.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "scripts/build_powerbi_model.py"], cwd=ROOT, check=True)
    print("Alignment applied. Run the pipeline, then open the editable PBIP in Power BI Desktop.")

if __name__ == "__main__":
    main()
