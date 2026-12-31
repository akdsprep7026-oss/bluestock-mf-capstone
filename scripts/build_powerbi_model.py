"""Generate a Power BI TMDL semantic model with measures, typed imports and relationships. Use only when intentionally rebuilding the model."""
from pathlib import Path
import pandas as pd
import uuid

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard" / "data"
OUT = ROOT / "dashboard" / "semantic_model.tmdl"

lines = [
    "createOrReplace",
    "",
    "\tmodel Model",
    "\t\tculture: en-US",
    "\t\tdefaultPowerBIDataSourceVersion: powerBI_V3",
    "\t\tsourceQueryCulture: en-US"
]

def add(level, text):
    """Append an entry to the generated output."""
    lines.append("\t" * level + text)

def uid():
    """Return a unique identifier."""
    return str(uuid.uuid4())

measures = {
    "FactAUM": [
        ("Industry AUM (Brief)", "81", "0.00"),
        ("Industry Schemes (Brief)", "1908", "#,##0"),
        ("Covered AUM", "SUM(FactAUM[aum_lakh_crore])", "0.00"),
        ("Latest Covered AUM", "CALCULATE([Covered AUM], FactAUM[date] = MAX(FactAUM[date]))", "0.00"),
        ("Latest Covered Schemes", "CALCULATE(SUM(FactAUM[num_schemes]), FactAUM[date] = MAX(FactAUM[date]))", "#,##0")
    ],
    "FactSIP": [
        ("SIP Inflow", "SUM(FactSIP[sip_inflow_crore])", "#,##0"),
        ("Latest SIP Inflow", "CALCULATE([SIP Inflow], FactSIP[date] = MAX(FactSIP[date]))", "#,##0"),
        ("Nifty 50 Close", "AVERAGE(FactSIP[nifty50_month_end])", "#,##0.00")
    ],
    "FactFolios": [
        ("Latest Folios", "CALCULATE(SUM(FactFolios[total_folios_crore]), FactFolios[date] = MAX(FactFolios[date]))", "0.00")
    ],
    "FactPerformance": [
        ("Fund Return 3Y", "AVERAGE(FactPerformance[calc_cagr_3yr_pct])", "0.00"),
        ("Fund Risk", "AVERAGE(FactPerformance[calc_annualised_volatility_pct])", "0.00"),
        ("Fund AUM", "SUM(FactPerformance[aum_crore])", "#,##0"),
        ("Fund Score", "AVERAGE(FactPerformance[calc_fund_score])", "0.00")
    ],
    "FactNAV": [
        ("Fund NAV Indexed", "AVERAGE(FactNAV[nav_indexed])", "0.00"),
        ("Benchmark Indexed", "AVERAGE(FactNAV[nifty50_indexed])", "0.00")
    ],
    "FactTransactions": [
        ("Transaction Amount", "SUM(FactTransactions[amount_inr])", "#,##0"),
        ("Transaction Amount Cr", "DIVIDE([Transaction Amount],10000000)", "0.00"),
        ("Transaction Count", "COUNTROWS(FactTransactions)", "#,##0"),
        ("Average SIP Amount", 'CALCULATE(AVERAGE(FactTransactions[amount_inr]), FactTransactions[transaction_type] = "SIP")', "#,##0.00"),
        ("Unique Investors", "DISTINCTCOUNT(FactTransactions[investor_id])", "#,##0")
    ],
    "FactCategory": [
        ("Net Inflow", "SUM(FactCategory[net_inflow_crore])", "#,##0"),
        ("FY25 Net Inflow", "CALCULATE([Net Inflow], FILTER(ALL(DimDate), DimDate[date] >= DATE(2024,4,1) && DimDate[date] <= DATE(2025,3,31)))", "#,##0")
    ]
}

for file in sorted(DATA.glob("*.csv")):
    name = file.stem
    df = pd.read_csv(file)

    add(2, f"table {name}")
    add(3, f"lineageTag: {uid()}")

    for measure, formula, fmt in measures.get(name, []):
        add(3, f"measure '{measure}' = {formula}")
        add(4, f"formatString: {fmt}")

    conversions = []

    for col in df.columns:
        if col == "date" or col.endswith("_date"):
            dtype = "dateTime"
            mtype = "type date"
        elif pd.api.types.is_integer_dtype(df[col]):
            dtype = "int64"
            mtype = "Int64.Type"
        elif pd.api.types.is_numeric_dtype(df[col]):
            dtype = "double"
            mtype = "type number"
        else:
            dtype = "string"
            mtype = "type text"

        add(3, f"column '{col}'")
        add(4, f"dataType: {dtype}")
        add(4, f"sourceColumn: {col}")
        add(4, "summarizeBy: none")
        add(4, f"lineageTag: {uid()}")

        if dtype == "dateTime":
            add(4, "formatString: yyyy-MM-dd")
        elif dtype == "double":
            add(4, "formatString: 0.00")

        if (name == "DimFund" and col == "amfi_code") or (
            name == "DimDate" and col == "date"
        ):
            add(4, "isKey")

        conversions.append('{"' + col + '", ' + mtype + '}')

    filepath = str(file.resolve()).replace('"', '""')
    types = "{" + ", ".join(conversions) + "}"

    add(3, f"partition {name} = m")
    add(4, "mode: import")
    add(4, "source =")
    add(5, "let")
    add(6, f'Source = Csv.Document(File.Contents("{filepath}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),')
    add(6, "Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),")
    add(6, f'Typed = Table.TransformColumnTypes(Headers, {types}, "en-US")')
    add(5, "in")
    add(6, "Typed")

    print(f"[OK] {name}: {len(df):,} rows")

# Fund relationships
for table in [
    "FactNAV", "FactPerformance",
    "FactTransactions", "FactHoldings"
]:
    add(2, f"relationship {uid()}")
    add(3, f"fromColumn: {table}.amfi_code")
    add(3, "toColumn: DimFund.amfi_code")

# Date relationships
for table in [
    "FactNAV", "FactAUM", "FactSIP",
    "FactCategory", "FactFolios",
    "FactTransactions", "FactHoldings",
    "FactBenchmark"
]:
    add(2, f"relationship {uid()}")
    add(3, f"fromColumn: {table}.date")
    add(3, "toColumn: DimDate.date")

OUT.write_text("\n".join(lines), encoding="utf-8")

print("\n11 tables configured")
print("12 relationships configured")
print(f"{sum(map(len, measures.values()))} DAX measures configured")
print("TMDL model saved:", OUT)
