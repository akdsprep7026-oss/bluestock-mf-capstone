"""Reproduce the offline mutual fund analytics workflow or validate the existing release."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "reports" / "pipeline_run.log"


def run(label: str, args: list[str], stream) -> None:
    """Run a stage using the active Python interpreter; preserve its output in the log."""
    print(f"[RUN] {label}", flush=True)
    stream.write(f"\n=== {label} ===\n")
    stream.flush()
    subprocess.run([sys.executable, *args], cwd=ROOT, stdout=stream,
                   stderr=subprocess.STDOUT, check=True)
    print(f"[OK]  {label}", flush=True)


def main() -> int:
    """Parse options, execute the offline stages in order and stop on any failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-only", action="store_true",
                        help="Check existing release outputs without recalculating them.")
    parser.add_argument("--kernel", default="bluestock",
                        help="Registered Jupyter kernel name (default: bluestock).")
    parser.add_argument("--rebuild-powerbi-model", action="store_true",
                        help="Regenerate TMDL only; does not overwrite the saved dashboard.")
    args = parser.parse_args()
    if args.validate_only:
        return subprocess.call([sys.executable, "scripts/validate_release.py"], cwd=ROOT)
    LOG.parent.mkdir(exist_ok=True)
    try:
        from jupyter_client.kernelspec import KernelSpecManager
        if args.kernel not in KernelSpecManager().find_kernel_specs():
            parser.error(f"Kernel {args.kernel!r} is missing. Register it with: "
                         f'python -m ipykernel install --user --name {args.kernel}')
        steps = [
            ("Source ingestion", ["scripts/data_ingestion.py"]),
            ("Fund identity validation", ["scripts/fund_master_analysis.py"]),
            ("Data cleaning", ["scripts/clean_day2_data.py"]),
            ("SQLite load", ["scripts/load_day2_database.py"]),
            ("SQL query tests", ["scripts/test_day2_queries.py"]),
            ("Build performance notebook", ["scripts/create_day3_notebook.py"]),
            ("Execute performance notebook", ["-m", "jupyter", "nbconvert", "--to",
                 "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=900",
                 f"--ExecutePreprocessor.kernel_name={args.kernel}",
                 "notebooks/04_performance_analytics.ipynb"]),
            ("EDA and risk analytics", ["scripts/build_eda_risk_notebooks.py",
                 "--project-root", str(ROOT), "--kernel", args.kernel]),
            ("Dashboard CSV preparation", ["scripts/prepare_dashboard_data.py"]),
            ("Ingestion and cleaning evidence notebooks", ["scripts/build_etl_notebooks.py", "--kernel", args.kernel]),
        ]
        if args.rebuild_powerbi_model:
            steps.append(("Generate TMDL", ["scripts/build_powerbi_model.py"]))
        with LOG.open("w", encoding="utf-8") as stream:
            for label, command in steps:
                run(label, command, stream)
        print("Offline analytics refreshed. Saved PBIX/PDF/PNG and final deliverables were not overwritten.")
        print("Refresh the PBIX in Power BI Desktop and re-export if inputs or results have changed.")
        print(f"Detailed execution log: {LOG}")
        return subprocess.call([sys.executable, "scripts/validate_release.py", "--offline-only"], cwd=ROOT)
    except (subprocess.CalledProcessError, ImportError) as exc:
        print(f"[FAILED] {exc}\nSee {LOG}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
