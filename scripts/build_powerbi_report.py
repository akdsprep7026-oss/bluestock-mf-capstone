"""Generate a draft PBIR report layout. Back up existing pages first; do not rerun over a manually finalized dashboard."""
import json
import uuid
import shutil
import tempfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
REPORT = DASH / "mf_dashboard.Report"
PAGES = REPORT / "definition" / "pages"

def uid():
    """Return a unique identifier."""
    return uuid.uuid4().hex[:20]

def write(path, data):
    """Serialize the PBIR JSON definition to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

def lit(value):
    """Encode a constant as a Power BI expression literal."""
    if isinstance(value, bool):
        value = str(value).lower()
    elif isinstance(value, str):
        value = "'" + value.replace("'", "''") + "'"
    elif isinstance(value, int):
        value = str(value) + "L"
    return {"expr": {"Literal": {"Value": str(value)}}}

def color(value):
    """Encode a color as a Power BI expression."""
    return {"solid": {"color": lit(value)}}

def field(table, column, measure=False):
    """Build a semantic model field reference."""
    return {
        "Measure" if measure else "Column": {
            "Expression": {"SourceRef": {"Entity": table}},
            "Property": column
        }
    }

def projection(table, column, measure=False, label=None):
    """Build a visual field projection."""
    return {
        "field": field(table, column, measure),
        "queryRef": f"{table}.{column}",
        "nativeQueryRef": label or column,
        "displayName": label or column
    }

def C(table, column, label=None):
    """Create a column projection."""
    return projection(table, column, False, label)

def M(table, measure, label=None):
    """Create a measure projection."""
    return projection(table, measure, True, label)

def A(table, column, label):
    """Create an aggregation projection."""
    return {
        "field": {
            "Aggregation": {
                "Expression": field(table, column),
                "Function": 1
            }
        },
        "queryRef": f"Avg({table}.{column})",
        "nativeQueryRef": label,
        "displayName": label
    }

NAVY = "#203B64"
BLUE = "#246BCE"
TEAL = "#159C98"
BG = "#F1F5FA"

index = json.loads(
    (PAGES / "pages.json").read_text(encoding="utf-8-sig")
)

original = json.loads(
    next(PAGES.glob("*/page.json")).read_text(
        encoding="utf-8-sig"
    )
)

backup = Path(tempfile.mkdtemp(prefix="bluestock_backup_"))
shutil.copytree(PAGES, backup / "pages")
stage = backup / "new_pages"
stage.mkdir()

page_ids = []
visual_count = 0

def make_page(title, drillthrough=False):
    """Create a page definition, optionally with drill-through."""
    pid = uid()

    page = {
        "$schema": original["$schema"],
        "name": pid,
        "displayName": title,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
        "objects": {
            "background": [{
                "properties": {
                    "color": color(BG),
                    "transparency": lit(0)
                }
            }]
        }
    }

    if drillthrough:
        filter_id = "Filter" + uid()
        column = field("DimFund", "amfi_code")
        page["visibility"] = "HiddenInViewMode"
        page["filterConfig"] = {
            "filters": [{
                "name": filter_id,
                "field": column,
                "type": "Categorical",
                "howCreated": "Drillthrough"
            }]
        }
        page["pageBinding"] = {
            "name": "Pod",
            "type": "Drillthrough",
            "parameters": [{
                "name": "Param_" + filter_id,
                "boundFilter": filter_id,
                "fieldExpr": column
            }]
        }

    write(stage / pid / "page.json", page)
    page_ids.append(pid)
    return pid

def visual(pid, kind, title, x, y, w, h,
           roles=None, objects=None, sort=None, filters=None):

    """Create a visual definition at the specified canvas position."""
    global visual_count
    vid = uid()
    visual_count += 1

    v = {
        "visualType": kind,
        "drillFilterOtherVisuals": True,
        "visualContainerObjects": {
            "title": [{
                "properties": {
                    "show": lit(bool(title)),
                    "text": lit(title),
                    "fontColor": color(NAVY)
                }
            }],
            "background": [{
                "properties": {
                    "show": lit(True),
                    "color": color("#FFFFFF"),
                    "transparency": lit(0)
                }
            }]
        }
    }

    if roles:
        v["query"] = {
            "queryState": {
                role: {"projections": values}
                for role, values in roles.items()
            }
        }

    if sort:
        v["query"]["sortDefinition"] = {
            "sort": [{
                "field": sort[0]["field"],
                "direction": sort[1]
            }]
        }

    if objects:
        v["objects"] = objects

    result = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json",
        "name": vid,
        "position": {
            "x": x, "y": y,
            "width": w, "height": h,
            "z": visual_count * 1000,
            "tabOrder": visual_count
        },
        "visual": v
    }

    if filters:
        result["filterConfig"] = {"filters": filters}

    write(stage / pid / "visuals" / vid / "visual.json", result)
    return vid

def text(pid, value, x, y, w, h, size=12):
    """Add a text box visual."""
    visual(
        pid, "textbox", "", x, y, w, h,
        objects={
            "general": [{
                "properties": {
                    "paragraphs": [{
                        "textRuns": [{
                            "value": value,
                            "textStyle": {
                                "fontSize": f"{size}pt"
                            }
                        }]
                    }]
                }
            }]
        }
    )

def header(pid, title):
    """Add the dashboard page header."""
    text(pid, "BLUESTOCK FINTECH  |  " + title,
         16, 12, 1248, 52, 22)

def card(pid, title, measure, x, y, w=300):
    """Add a KPI card bound to a measure."""
    visual(pid, "card", title, x, y, w, 115,
           {"Values": [measure]})

def slicer(pid, title, col, x, y, w=300):
    """Add a slicer bound to a model column."""
    visual(pid, "slicer", title, x, y, w, 95,
           {"Values": [col]})

def chart(pid, kind, title, x, y, w, h,
          category, measures, sort=None):
    """Create a chart with the supplied projections and formatting."""
    visual(
        pid, kind, title, x, y, w, h,
        {"Category": [category], "Y": measures},
        sort=sort
    )

# PAGE 1 - INDUSTRY OVERVIEW
p = make_page("Industry Overview")
header(p, "Industry Overview")

card(p, "Industry AUM - lakh crore | Brief",
     M("FactAUM", "Industry AUM (Brief)"), 16, 76)
card(p, "Latest SIP inflow - INR crore",
     M("FactSIP", "Latest SIP Inflow"), 332, 76)
card(p, "Investor folios - crore",
     M("FactFolios", "Latest Folios"), 648, 76)
card(p, "Industry scheme count | Brief",
     M("FactAUM", "Industry Schemes (Brief)"), 964, 76)

text(p,
     "December 2025 industry figures per capstone brief. "
     "Supplied dataset covers 10 AMCs: INR 62.74 lakh crore "
     "and 1,522 schemes.", 16, 204, 1248, 54, 12)

chart(
    p, "lineChart", "Covered AMC AUM trend | Lakh crore",
    16, 270, 610, 430,
    C("FactAUM", "date", "Reporting date"),
    [M("FactAUM", "Covered AUM")],
    (C("FactAUM", "date"), "Ascending")
)

chart(
    p, "clusteredBarChart", "Latest AUM by AMC | Lakh crore",
    638, 270, 626, 430,
    C("FactAUM", "fund_house", "Fund house"),
    [M("FactAUM", "Latest Covered AUM")],
    (M("FactAUM", "Latest Covered AUM"), "Descending")
)

# PAGE 2 - FUND PERFORMANCE
p = make_page("Fund Performance")
header(p, "Fund Performance")

slicer(p, "Fund house", C("DimFund", "fund_house"), 16, 74)
slicer(p, "Category", C("DimFund", "category"), 332, 74)
slicer(p, "Plan", C("DimFund", "plan"), 648, 74)
slicer(p, "Select scheme", C("DimFund", "scheme_name"), 964, 74)

visual(
    p, "scatterChart",
    "Risk vs 3-year return | Bubble size: AUM",
    16, 182, 510, 260,
    {
        "Category": [C("DimFund", "scheme_name")],
        "X": [M("FactPerformance", "Fund Return 3Y", "Return %")],
        "Y": [M("FactPerformance", "Fund Risk", "Std dev %")],
        "Size": [M("FactPerformance", "Fund AUM")],
        "Tooltips": [M("FactPerformance", "Fund Score")]
    }
)

visual(
    p, "tableEx", "Fund scorecard | Right-click to drill through",
    538, 182, 726, 260,
    {"Values": [
        C("DimFund", "scheme_name", "Scheme"),
        C("DimFund", "amfi_code", "AMFI"),
        M("FactPerformance", "Fund Score", "Score"),
        M("FactPerformance", "Fund Return 3Y", "Return %"),
        M("FactPerformance", "Fund Risk", "Risk %"),
        M("FactPerformance", "Fund AUM", "AUM Cr")
    ]},
    sort=(M("FactPerformance", "Fund Score"), "Descending")
)

chart(
    p, "lineChart",
    "Selected fund(s) versus Nifty 50 | Base 100",
    16, 454, 1248, 246,
    C("FactNAV", "date", "Date"),
    [
        M("FactNAV", "Fund NAV Indexed", "Mean fund index"),
        M("FactNAV", "Benchmark Indexed", "Nifty 50")
    ],
    (C("FactNAV", "date"), "Ascending")
)

# PAGE 3 - INVESTOR ANALYTICS
p = make_page("Investor Analytics")
header(p, "Investor Analytics")

slicer(p, "State", C("FactTransactions", "state"), 16, 74, 406)
slicer(p, "Age group", C("FactTransactions", "age_group"), 437, 74, 406)
slicer(p, "City tier", C("FactTransactions", "city_tier"), 858, 74, 406)

chart(
    p, "clusteredBarChart", "Transaction amount by state | INR crore",
    16, 182, 620, 250,
    C("FactTransactions", "state"),
    [M("FactTransactions", "Transaction Amount Cr")],
    (M("FactTransactions", "Transaction Amount Cr"), "Descending")
)

chart(
    p, "donutChart", "Transaction type split | Number of transactions",
    648, 182, 616, 250,
    C("FactTransactions", "transaction_type"),
    [M("FactTransactions", "Transaction Count")]
)

chart(
    p, "clusteredBarChart", "Average SIP amount by age group | INR",
    16, 444, 620, 256,
    C("FactTransactions", "age_group"),
    [M("FactTransactions", "Average SIP Amount")]
)

chart(
    p, "lineChart", "Monthly transaction volume | Count",
    648, 444, 616, 256,
    C("DimDate", "month"),
    [M("FactTransactions", "Transaction Count")],
    (C("DimDate", "month"), "Ascending")
)

# PAGE 4 - SIP AND MARKET TRENDS
p = make_page("SIP & Market Trends")
header(p, "SIP & Market Trends")

visual(
    p, "lineClusteredColumnComboChart",
    "Monthly SIP inflow vs Nifty 50 | 2022-2025",
    16, 74, 1248, 270,
    {
        "Category": [C("FactSIP", "month")],
        "Y": [M("FactSIP", "SIP Inflow", "SIP INR crore")],
        "Y2": [M("FactSIP", "Nifty 50 Close", "Nifty 50 points")]
    },
    sort=(C("FactSIP", "month"), "Ascending")
)

# Conditional-format heatmap
category = pd.read_csv(DASH / "data" / "FactCategory.csv")
low = min(0, float(category.net_inflow_crore.min()))
high = max(1, float(category.net_inflow_crore.max()))

def stop(hexcolor, number):
    """Define a conditional formatting gradient stop."""
    return {
        "color": {"Literal": {"Value": "'" + hexcolor + "'"}},
        "value": {"Literal": {"Value": str(number) + "D"}}
    }

gradient = {
    "solid": {
        "color": {
            "expr": {
                "FillRule": {
                    "Input": {
                        "SelectRef": {
                            "ExpressionName": "FactCategory.Net Inflow"
                        }
                    },
                    "FillRule": {
                        "linearGradient3": {
                            "min": stop("#F2A9A9", low),
                            "mid": stop("#FFFFFF", 0),
                            "max": stop("#65BAC8", high)
                        }
                    }
                }
            }
        }
    }
}

visual(
    p, "pivotTable", "Category net inflow heatmap | INR crore",
    16, 356, 805, 344,
    {
        "Rows": [C("FactCategory", "category")],
        "Columns": [C("FactCategory", "month")],
        "Values": [M("FactCategory", "Net Inflow")]
    },
    objects={
        "values": [{
            "properties": {"backColor": gradient},
            "selector": {
                "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                "metadata": "FactCategory.Net Inflow"
            }
        }]
    }
)

top_filter = {
    "name": uid(),
    "field": field("FactCategory", "category"),
    "type": "TopN",
    "filter": {
        "Version": 2,
        "From": [{"Name": "c", "Entity": "FactCategory", "Type": 0}],
        "Where": [{
            "Condition": {
                "VisualTopN": {
                    "Expression": {
                        "Column": {
                            "Expression": {"SourceRef": {"Source": "c"}},
                            "Property": "category"
                        }
                    },
                    "Count": {"Literal": {"Value": "5L"}},
                    "OrderBy": field("FactCategory", "FY25 Net Inflow"),
                    "IsAscending": False
                }
            }
        }]
    }
}

visual(
    p, "clusteredBarChart", "Top 5 categories | FY2024-25",
    833, 356, 431, 344,
    {
        "Category": [C("FactCategory", "category")],
        "Y": [M("FactCategory", "FY25 Net Inflow")]
    },
    sort=(M("FactCategory", "FY25 Net Inflow"), "Descending"),
    filters=[top_filter]
)

# PAGE 5 - DRILL-THROUGH DETAIL
p = make_page("NAV Detail", drillthrough=True)
header(p, "Fund NAV Detail")

text(p, "Select a scheme on the Fund Performance page "
     "and use Drill through > NAV Detail.",
     16, 74, 1248, 50)

chart(
    p, "lineChart", "Daily observed NAV | INR",
    16, 136, 1248, 245,
    C("FactNAV", "date"),
    [A("FactNAV", "nav", "NAV INR")],
    (C("FactNAV", "date"), "Ascending")
)

chart(
    p, "lineChart", "Fund versus benchmark | Base 100",
    16, 393, 1248, 307,
    C("FactNAV", "date"),
    [
        M("FactNAV", "Fund NAV Indexed"),
        M("FactNAV", "Benchmark Indexed")
    ],
    (C("FactNAV", "date"), "Ascending")
)

# Finish page definitions
index["pageOrder"] = page_ids
index["activePageName"] = page_ids[0]
write(stage / "pages.json", index)

# Validate generated JSON
for file in stage.rglob("*.json"):
    json.loads(file.read_text(encoding="utf-8"))

shutil.rmtree(PAGES)
shutil.copytree(stage, PAGES)

# Custom colour theme
theme = {
    "name": "Bluestock Analytics",
    "dataColors": [
        BLUE, TEAL, NAVY, "#7DBCE8",
        "#E5B458", "#E47F89", "#7486B5"
    ],
    "background": "#FFFFFF",
    "foreground": NAVY,
    "tableAccent": BLUE
}

write(DASH / "bluestock_theme.json", theme)

print("Dashboard report generated successfully.")
print("Report pages:", len(page_ids))
print("Visuals:", visual_count)
print("Backup:", backup / "pages")
print("Theme:", DASH / "bluestock_theme.json")
print("Open mf_dashboard.pbip to review the dashboard.")
