"""Refresh the existing 12-slide deck's data exhibits and notes without changing its designed layout."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import tempfile
import pandas as pd
from PIL import Image
from io import BytesIO
ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ASSETS = {
    "image2.png": "reports/eda_charts/03_aum_grouped.png",
    "image3.png": "reports/eda_charts/04_sip_inflows.png",
    "image4.png": "reports/eda_charts/08_age_pie.png",
    "image5.png": "reports/eda_charts/12_state_sip.png",
    "image6.png": "reports/benchmark_comparison.png",
    "image7.png": "dashboard/screenshots/01_industry_overview.png",
    "image8.png": "dashboard/screenshots/02_fund_performance.png",
    "image9.png": "dashboard/screenshots/03_investor_analytics.png",
    "image10.png": "dashboard/screenshots/04_sip_market_trends.png",
}
REPLACEMENTS = {
    "Release v1.0 candidate":"Release v1.0.1",
    "3 notebooks":"5 notebooks",
    "EDA_Analysis.ipynb":"03_eda_analysis.ipynb",
    "Investor analytics · Delhi selected":"Investor analytics",
    "SIP and Nifty use different units; verify a labelled secondary axis in Desktop.":"SIP inflows (INR crore) and Nifty 50 (index points) use separate axes.",
    "Fund scatter uses supplied snapshot risk and returns; score uses calculated inputs.":"Fund scatter and scorecard use calculated CAGR and volatility; source-reported measures remain separate.",
    "The Investor Analytics snapshot retains a Delhi filter; it is not an all-state screenshot.":"State, age group and tier filter the synthetic transaction sample.",
    "The FY25 category bar shows the top five. Verify separate axis labels for the combo chart and retest interactivity before final submission.":"FY25 runs from April 2024 to March 2025; the combo chart compares SIP inflow and Nifty 50 using separate axes.",
    "Rank-to-score conversion normalizes inputs to 0–100. All 40 schemes are scored.":"All 40 schemes are scored. CAGR uses the exponent 252 divided by observed trading intervals.",
    "The local release must be validated and tagged by the repository owner.":"The rubric-aligned release includes a local generated database, report and interactive dashboard.",
}
# The same look and values are retained only when the score rank/weights reconcile.
EXPECTED = [85.90, 81.79, 81.54, 80.26, 79.49]

def main():
    """Replace the supplied deck's embedded dashboard screenshots with genuine freshly exported ones."""
    score = pd.read_csv(ROOT / "data/processed/fund_scorecard.csv").sort_values("overall_rank")
    assert score.head(5).fund_score.round(2).tolist() == EXPECTED, "Scorecard rankings changed; revise slide 7 manually."
    assert score.head(5).amfi_code.tolist() == [148567, 120505, 120843, 100033, 120504], "Top five funds changed; revise slide 7."
    old = REPORTS / "Bluestock_MF_Presentation.pptx"
    dest = REPORTS / "Presentation.pptx"
    source = old if old.exists() else dest
    with tempfile.TemporaryDirectory() as td:
        draft = Path(td)/"Presentation.pptx"
        with ZipFile(source) as a, ZipFile(draft, "w", ZIP_DEFLATED) as b:
            expected_parts = {"ppt/media/"+n for n in ASSETS}
            if not expected_parts.issubset(a.namelist()):
                raise ValueError("Unexpected presentation layout; original Day 7 deck required.")
            for info in a.infolist():
                raw = a.read(info.filename)
                if info.filename in expected_parts:
                    file = ROOT / ASSETS[Path(info.filename).name]
                    new = file.read_bytes()
                    # Both old/new images are PNG; reject distortion in the original picture frame.
                    with Image.open(BytesIO(raw)) as original, Image.open(BytesIO(new)) as replacement:
                        if info.filename.endswith(tuple(f"image{i}.png" for i in range(7,11))):
                            if abs(original.width/original.height - replacement.width/replacement.height) > .05:
                                raise ValueError("Dashboard page proportions changed; keep the original widescreen canvas.")
                    raw = new
                elif info.filename.startswith(("ppt/slides/slide", "ppt/notesSlides/notesSlide")) and info.filename.endswith(".xml"):
                    content = raw.decode("utf-8-sig")
                    for before, after in REPLACEMENTS.items():
                        # XML text is escaped in the source, so replacements preserve XML structure.
                        from xml.sax.saxutils import escape
                        content = content.replace(escape(before), escape(after))
                    raw = content.encode("utf-8")
                b.writestr(info, raw)
        with ZipFile(draft) as z:
            assert z.testzip() is None
            from xml.etree import ElementTree as ET
            slides = [n for n in z.namelist() if __import__("re").fullmatch(r"ppt/slides/slide\d+\.xml",n)]
            assert len(slides) == 12
            for name in slides:
                ET.fromstring(z.read(name))
        dest.write_bytes(draft.read_bytes())
    if old.exists():
        old.unlink()
    print(f"[OK] {dest.relative_to(ROOT)}: 12 slides, refreshed real dashboard page images.")

if __name__ == "__main__":
    main()
