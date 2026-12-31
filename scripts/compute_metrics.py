"""Build and execute the fund performance notebook and export its computed metrics."""
import argparse
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    """Run the notebook builder and execute with a configurable Jupyter kernel."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", default="bluestock")
    args = parser.parse_args()
    subprocess.run([sys.executable, "scripts/create_day3_notebook.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook",
                    "--execute", "--inplace", "--ExecutePreprocessor.timeout=900",
                    f"--ExecutePreprocessor.kernel_name={args.kernel}",
                    "notebooks/04_performance_analytics.ipynb"], cwd=ROOT, check=True)

if __name__ == "__main__":
    main()
