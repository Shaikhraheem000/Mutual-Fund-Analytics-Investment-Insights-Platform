# Data Quality & Source Validation Summary

## 1. Dataset Ingestion
- All 10 source CSV datasets in `data/raw/` were ingested and profiled using Pandas.
- Dataset structure was inspected for shape, data types, null counts, and duplicate rows.

## 2. Missing Value Assessment
- `04_monthly_sip_inflows.csv` contains 12 expected missing values in `yoy_growth_pct` for the initial 12-month period where prior-year baseline data is unavailable.
- All other primary datasets have zero missing values in raw form.

## 3. AMFI Code Referential Validation
- `01_fund_master.csv` contains 40 unique schemes.
- `02_nav_history.csv` contains 40 unique schemes.
- Every AMFI code in Fund Master exists in NAV History (0 orphan scheme codes).

## 4. Live MFAPI Metadata Validation
Live NAV history was fetched from `https://api.mfapi.in/mf/{amfi_code}` for 6 target AMFI codes (`live_nav_*.csv`). Comparing common scheme labels against live MFAPI metadata revealed name mismatches on 5 of the 6 codes:

- **`125497`**
  - Reference label: `HDFC_Top_100`
  - Live MFAPI result: `SBI Small Cap Fund - Direct Plan - Growth`
- **`119551`**
  - Reference label: `SBI_Bluechip`
  - Live MFAPI result: `Aditya Birla Sun Life Banking & PSU Debt Fund - DIRECT - IDCW`
- **`120503`**
  - Reference label: `ICICI_Bluechip`
  - Live MFAPI result: `Axis ELSS Tax Saver Fund - Direct Plan - Growth Option`
- **`118632`**
  - Reference label: `Nippon_Large_Cap`
  - Live MFAPI result: `Nippon India Large Cap Fund - Direct Plan Growth Plan - Growth Option`
- **`119092`**
  - Reference label: `Axis_Bluechip`
  - Live MFAPI result: `HDFC Money Market Fund - Growth Option - Direct Plan`
- **`120841`**
  - Reference label: `Kotak_Bluechip`
  - Live MFAPI result: `quant Mid Cap Fund - Growth Option - Direct Plan`

## 5. Key Data Governance Rule
The AMFI scheme code should be treated as the authoritative primary key when ingesting live API data, with scheme names sourced directly from the API metadata rather than assumed from static labels. Raw API files are preserved unmodified in `data/raw/`.
