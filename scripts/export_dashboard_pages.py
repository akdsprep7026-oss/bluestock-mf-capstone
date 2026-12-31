"""Render the four already-exported dashboard PDF pages as high-resolution PNGs."""
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "dashboard" / "Dashboard.pdf"
OUT = ROOT / "dashboard" / "screenshots"

OUT.mkdir(parents=True, exist_ok=True)

names = [
    "01_industry_overview",
    "02_fund_performance",
    "03_investor_analytics",
    "04_sip_market_trends"
]

with pymupdf.open(PDF) as doc:

    print("Total PDF pages:", len(doc))

    if len(doc) != 4:
        raise ValueError("Expected exactly 4 dashboard pages.")

    for i, page in enumerate(doc):

        image = page.get_pixmap(dpi=200, alpha=False)
        output = OUT / f"{names[i]}.png"

        image.save(str(output))

        print(f"[OK] {output.name}")
        print(f"Resolution: {image.width} x {image.height}")

print("\nAll 4 dashboard pages exported successfully.")
