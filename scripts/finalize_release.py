"""Verify native dashboard filters, refresh actual PDF/PNG/report/slides, and record release hashes."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
from zipfile import ZipFile
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
PBIX = DASH / "bluestock_mf.pbix"
PDF = DASH / "Dashboard.pdf"
REPORTS = ROOT / "reports"

def check_dashboard():
    """Require a newly saved PBIX with at least two slicers on all five pages."""
    if not PBIX.is_file():
        raise FileNotFoundError("Save the refreshed PBIP as dashboard/bluestock_mf.pbix in Power BI Desktop.")
    with ZipFile(PBIX) as z:
        assert z.testzip() is None
        files = [n for n in z.namelist() if n.startswith("Report/definition/pages/") and n.endswith("/page.json")]
        if len(files) != 5:
            raise ValueError("Expected the four visible report pages and hidden drill-through page.")
        for path in files:
            page = json.loads(z.read(path).decode("utf-8-sig"))
            prefix = path.rsplit("/",1)[0]+"/visuals/"
            visuals = [json.loads(z.read(n).decode("utf-8-sig")) for n in z.namelist() if n.startswith(prefix) and n.endswith("/visual.json")]
            count = sum(v.get("visual",{}).get("visualType") == "slicer" for v in visuals)
            if count < 2:
                raise ValueError(f"{page['displayName']} has {count} slicers; the rubric requires at least two.")
            print(f"[OK] {page['displayName']}: {count} slicers")
    with pymupdf.open(PDF) as doc:
        if len(doc)!=4:
            raise ValueError("Export exactly the four visible Power BI pages to Dashboard.pdf.")
        # Detect the previous unaligned export: the new slicer headings must be present in the actual PDF text.
        for i, labels in [(0, ("Reporting year", "Fund house")), (3, ("Year","Month"))]:
            text = doc[i].get_text().lower()
            if not all(label.lower() in text for label in labels):
                raise ValueError(f"Dashboard PDF page {i+1} lacks the new slicer labels; export the refreshed dashboard again.")
    if PDF.stat().st_mtime + 10 < PBIX.stat().st_mtime:
        raise ValueError("Dashboard.pdf predates the final PBIX. Export PDF after saving PBIX.")

def run(script):
    subprocess.run([sys.executable, f"scripts/{script}"], cwd=ROOT, check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop-reviewed", action="store_true",
                        help="Confirm you actually tested the refreshed dashboard, filters, drill-through, FY25 top five and secondary axis, cleared filters and exported PDF.")
    args=parser.parse_args()
    if not args.desktop_reviewed:
        parser.error("Complete the Desktop review checklist before using --desktop-reviewed.")
    check_dashboard()
    subprocess.run([sys.executable, "scripts/validate_release.py", "--offline-only"], cwd=ROOT, check=True)
    run("export_dashboard_pages.py")
    run("build_final_report.py")
    run("refresh_presentation.py")
    manifest_paths = ["dashboard/bluestock_mf.pbix", "dashboard/Dashboard.pdf",
                      "reports/Final_Report.pdf", "reports/Presentation.pptx",
                      "data/processed/fund_scorecard.csv", "data/processed/alpha_beta.csv",
                      "data/processed/var_cvar_report.csv",
                      *[str(p.relative_to(ROOT).as_posix()) for p in sorted((DASH/"screenshots").glob("*.png"))]]
    manifest={"version":"v1.0.1","desktop_review_attested_by_user":True,
              "sha256":{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in manifest_paths}}
    (REPORTS/"release_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    old = DASH / "bluestock_mf_dashboard.pbix"
    if old.exists():
        old.unlink()  # replacement verified above; original available in Git v1.0
    result=subprocess.run([sys.executable,"scripts/validate_release.py"],cwd=ROOT,check=True, capture_output=True,text=True, encoding="utf-8",errors="replace")
    print(result.stdout)
    checklist = REPORTS / "Day7_Self_Review.md"
    review = checklist.read_text(encoding="utf-8")
    for line in [
        "Run the complete pipeline and confirm OFFLINE CHECKS PASSED.",
        "Open the regenerated PBIP; refresh; test all dropdowns, tooltips, drill-through and return navigation.",
        "Check SIP/Nifty left and right axes, FY25 top five, and clear all slicers.",
        "Save final PBIX and export the four-page PDF; run finalize_release.py --desktop-reviewed."
    ]:
        review = review.replace("- [ ] " + line, "- [x] " + line)
    checklist.write_text(review, encoding="utf-8")
    (REPORTS/"final_validation.txt").write_text(result.stdout,encoding="utf-8")
    print("FINAL RELEASE CHECKS PASSED. Visually inspect the new PDF and slides before your Git release.")
if __name__=="__main__":
    main()
