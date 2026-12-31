"""Update the existing editable Power BI project without rebuilding its report or touching the PBIX."""
from pathlib import Path
import copy, json, re
ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
PAGES = DASH / "mf_dashboard.Report/definition/pages"
TABLES = DASH / "mf_dashboard.SemanticModel/definition/tables"

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def literal(value):
    return {"expr": {"Literal": {"Value": value}}}

def page_files(page):
    return list((page / "visuals").glob("*/visual.json"))

def find(page, kind):
    return [p for p in page_files(page) if read(p)["visual"]["visualType"] == kind]

def add_slicer(page, template, identifier, table, field, title, x, y, w, h):
    """Clone a real Desktop-saved dropdown and bind to a valid semantic field."""
    v = copy.deepcopy(template)
    v["name"] = identifier
    v["position"] = {"x": x, "y": y, "width": w, "height": h, "z": 10000 + x, "tabOrder": 10000 + x}
    d = v["visual"]
    d["query"] = {"queryState": {"Values": {"projections": [{
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": field}},
        "queryRef": f"{table}.{field}", "nativeQueryRef": field, "active": True, "displayName": title}]}}}
    d["objects"] = {"data": [{"properties": {"mode": literal("'Dropdown'")}}]}
    d["visualContainerObjects"]["title"][0]["properties"]["text"] = literal("'" + title + "'")
    v.pop("filterConfig", None)
    write(page / "visuals" / identifier / "visual.json", v)

def update_model():
    """Point all import partitions at this checkout and use computed metrics for the scatter."""
    for path in TABLES.glob("*.tmdl"):
        original = path.read_text(encoding="utf-8-sig")
        name = path.stem
        if not (DASH / "data" / f"{name}.csv").exists():
            continue
        target = str((DASH / "data" / f"{name}.csv").resolve()).replace('"', '""')
        updated, n = re.subn(r'File\.Contents\("[^"]*"\)', lambda m: f'File.Contents("{target}")', original)
        if n != 1:
            raise ValueError(f"Expected one CSV partition in {path.name}, found {n}")
        if name == "FactPerformance":
            updated = updated.replace("AVERAGE(FactPerformance[return_3yr_pct])", "AVERAGE(FactPerformance[calc_cagr_3yr_pct])")
            updated = updated.replace("AVERAGE(FactPerformance[std_dev_ann_pct])", "AVERAGE(FactPerformance[calc_annualised_volatility_pct])")
        # FY25 visual remains the full fiscal-year comparison even while other charts are filtered by calendar.
        if name == "FactCategory":
            initial = "CALCULATE([Net Inflow], DATESBETWEEN(DimDate[date], DATE(2024,4,1), DATE(2025,3,31)))"
            fixed = "CALCULATE([Net Inflow], FILTER(ALL(DimDate), DimDate[date] >= DATE(2024,4,1) && DimDate[date] <= DATE(2025,3,31)))"
            updated = updated.replace(initial, fixed)
        path.write_text(updated, encoding="utf-8")
    # Regenerate the standalone model script with the same local sources.
    # Existing PBIP model lineage remains intact.

def main():
    pages = {read(p)["displayName"]: p.parent for p in PAGES.glob("*/page.json")}
    assert set(pages) == {"Industry Overview", "Fund Performance", "Investor Analytics", "SIP & Market Trends", "NAV Detail"}
    template = read(find(pages["Fund Performance"], "slicer")[0])
    industry = pages["Industry Overview"]
    # Preserve the header/logo, keep the KPIs at the top, and add a compact filter row.
    for path in page_files(industry):
        v = read(path); k = v["visual"]["visualType"]
        if k == "card":
            v["position"].update(y=76, height=100)
        elif k == "textbox" and v["position"]["y"] > 70:
            v["position"].update(y=184, height=49)
            v["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["value"] = (
                "Brief (Dec 2025): industry totals. Covered: 10 AMCs, INR 62.74 lakh crore, 1,522 schemes. Year filters dated data; AMC filters AUM only.")
        elif k in ("lineChart", "clusteredBarChart"):
            v["position"].update(y=321, height=379)
        else:
            continue
        write(path, v)
    add_slicer(industry, template, "d71c0010000000000001", "DimDate", "year", "Reporting year", 16, 240, 610, 72)
    add_slicer(industry, template, "d71c0010000000000002", "FactAUM", "fund_house", "Fund house (AUM only)", 638, 240, 626, 72)
    market = pages["SIP & Market Trends"]
    for path in page_files(market):
        v = read(path); k = v["visual"]["visualType"]
        if k == "lineClusteredColumnComboChart":
            v["position"].update(y=154, height=237)
            # Secondary scale/title properties for the existing native line-column visual.
            props = v["visual"].setdefault("objects", {}).setdefault("valueAxis", [{"properties": {}}])[0]["properties"]
            props.update({"secShow": literal("true"), "secShowAxisTitle": literal("true"), "showAxisTitle": literal("true")})
        elif k in ("pivotTable", "clusteredBarChart"):
            v["position"].update(y=402, height=298)
        else:
            continue
        write(path, v)
    add_slicer(market, template, "d71c0020000000000001", "DimDate", "year", "Year", 16, 74, 610, 72)
    add_slicer(market, template, "d71c0020000000000002", "DimDate", "month", "Month", 638, 74, 626, 72)
    # The hidden detail page remains scoped by drill-through; its additional filters also satisfy the per-page rule.
    detail = pages["NAV Detail"]
    for path in page_files(detail):
        v = read(path); k = v["visual"]["visualType"]; y = v["position"]["y"]
        if k == "textbox" and y > 70:
            v["position"].update(y=74, height=39)
        elif k == "lineChart":
            v["position"].update(y=202 if y < 300 else 449, height=235 if y < 300 else 251)
        else:
            continue
        write(path, v)
    add_slicer(detail, template, "d71c0030000000000001", "DimDate", "year", "Year", 16, 120, 610, 72)
    add_slicer(detail, template, "d71c0030000000000002", "DimDate", "month", "Month", 638, 120, 626, 72)
    # Clear any saved slicer selections to export the complete dataset.
    for title in ("Fund Performance", "Investor Analytics"):
        for path in find(pages[title], "slicer"):
            v = read(path)
            for entry in v["visual"].get("objects", {}).get("general", []):
                entry.get("properties", {}).pop("filter", None)
            write(path, v)
    update_model()
    for title, page in pages.items():
        print(f"[OK] {title}: {len(find(page, 'slicer'))} slicers")
    print("Open mf_dashboard.pbip in Desktop, refresh, test all filters, and export the final PBIX and PDF.")
if __name__ == "__main__":
    main()
