# Bluestock Mutual Fund Analytics - Day 1 Starter Kit

## 1. Folder setup

Keep this structure:

```text
bluestock_mf_capstone/
├── data/
│   ├── raw/          # Put all 10 supplied CSVs here
│   └── processed/
├── scripts/
│   ├── data_ingestion.py
│   └── live_nav_fetch.py
├── notebooks/
├── sql/
├── dashboard/
├── reports/
└── requirements.txt
```

The ingestion script accepts the original uploaded filenames with numeric prefixes. Put all 10 CSVs inside `data/raw/`; do not change their contents.

## 2. Install packages

Open a terminal in the project root and run:

```bash
python -m pip install -r requirements.txt
```

Note: `sqlite3` is included with standard Python and does not need a pip install.

## 3. Run Day 1 ingestion

```bash
python scripts/data_ingestion.py
```

It prints each dataset's row/column count, data types, missing-value count, duplicate count and sample rows. It also checks fund-master AMFI codes against NAV-history codes. The report is saved to `reports/day1_data_ingestion_report.txt`.

## 4. Download API NAV history

```bash
python scripts/live_nav_fetch.py
```

This fetches HDFC Top 100 and the five additional schemes listed in the project brief. Output CSVs are saved in `data/raw/`.

Run the API script only when you have an internet connection. If the API is unavailable, keep the error message and retry; do not fabricate NAV data.

## Important

- Keep an untouched copy of the supplied source CSV files in `data/raw/`.
- Do not automatically fill or delete missing values during Day 1. First identify and document them; cleaning is Day 2.
- Do not commit private credentials or API keys. This public API example does not require a key.
