# NHS Prescribing Insights

![API tests](https://github.com/Indooo95/nhs-prescribing-insights/actions/workflows/tests.yml/badge.svg)

**An end-to-end analysis of 18.4 million NHS prescriptions in England, built with PySpark on Databricks and Power BI.**

One month of primary care prescribing (October 2026) is taken through a Bronze → Silver → Gold data pipeline, validated at every layer and joined to official GP list sizes. A three-page Power BI dashboard then answers three questions:

1. How does medicine spending vary across Integrated Care Boards (ICBs)?
2. Which medicines cost the NHS the most, and why?
3. Which GP practices prescribe more antibiotics than expected?

**🔗 Live web app: [nhs-prescribing-insights.onrender.com/app](https://nhs-prescribing-insights.onrender.com/app)** (free hosting: the first visit after a quiet spell can take up to a minute to wake up)

![National overview](images/01_national_overview.png)

---

## Key findings

| | Finding |
| --- | --- |
| 💷 **Total spend** | £954.5m on medicines in one month, across 110 million items (average £8.68 per item). |
| 💉 **GLP-1 drugs** | Tirzepatide alone accounted for **9.42%** of all medicine spend (£89.9m), more than the entire medicine budget of the largest ICB. With semaglutide, GLP-1 drugs took **11.18%**. |
| ⚖️ **Two ways to cost the NHS** | Some medicines are expensive per item (tirzepatide, £234), others are cheap but prescribed in huge numbers (ramipril, £6; levothyroxine, £4). |
| 🏥 **Size is not cost** | The ICB with the biggest bill, North East and North Cumbria (£57.9m), has the **lowest** cost per item (£7.24). Birmingham and Solihull has the highest (£10.56), about 46% more per item. |
| 💊 **Antibiotics** | After adjusting for list size and patients' age and sex, **231 of 6,081 GP practices** are in the top 5% on both measures. Many are care-home or special-allocation services with unusual populations. |

> **Wording matters:** practices are described as *higher than expected*, not *over-prescribing*. The list is a prompt for local review, not evidence of inappropriate prescribing.

---

## Architecture

```mermaid
flowchart LR
    A[NHSBSA open data API<br/>English Prescribing Dataset] -->|stream 7.16 GB CSV| B[(Bronze<br/>raw, all text<br/>18,363,267 rows)]
    B -->|type, trim, validate| C[(Silver<br/>clean and checked<br/>18,363,267 rows)]
    L[NHS England<br/>GP list sizes by age and sex] --> D
    C -->|aggregate and join| D[(Gold<br/>3 summary tables)]
    D -->|SQL warehouse, Import mode| E[Power BI dashboard<br/>3 pages]
```

| Layer | Table | What it holds |
| --- | --- | --- |
| Bronze | `bronze_epd` | The published file exactly as received, every column read as text, plus lineage columns (`_source_file`, `_ingested_at`). |
| Silver | `silver_epd` | Typed and trimmed columns, dates converted, money as `decimal(18,2)`, codes kept as text, and a `product_type` flag (Medicine / Appliance). |
| Gold | `gold_icb_summary` | Spend, items, practices and cost per item by ICB. |
| Gold | `gold_chemical_summary` | Spend and items by medicine (active ingredient). |
| Gold | `gold_gp_antibiotics` | Antibiotic items per 1,000 patients and per 1,000 STAR-PU for 6,081 GP practices, with outlier flags. |

---

## Data quality checks

Every layer was checked before the next was built:

| Check | Result |
| --- | --- |
| Rows preserved Bronze → Silver | 18,363,267 → 18,363,267 |
| `TOTAL_QUANTITY` = `QUANTITY` × `ITEMS` | 0 mismatches |
| Nulls introduced by type conversion (month, items, cost) | 0 |
| Negative costs | 0 |
| 17-digit SNOMED codes kept intact | Yes (read as text, never as numbers) |
| Age-band list sizes equal total list sizes | 0 mismatches across 6,081 practices |
| Power BI totals match Databricks | £954.5m, 9.42%, 231 practices, medians 38.5 and 67.5 |

**Issues found and handled:**

- **Appliances are not medicines.** 1.88 million rows (10.3%) are dressings and appliances with 11-character BNF codes and no active ingredient. They are flagged and analysed separately.
- **NHS structures change.** April 2026 ICB mergers left 36 ICBs (not 42). Merged ICBs have new 5-character codes.
- **Placeholder values.** Unattributed prescriptions appear under an ICB coded `-` and practices named UNIDENTIFIED DOCTORS. They are kept in national totals and excluded from comparisons.
- **Outliers are often different organisations.** The highest antibiotic shares came from walk-in centres and urgent treatment centres. Joining official GP list sizes removed them objectively.
- **Biased denominators.** Antibiotics as a percentage of items unfairly flagged student practices, so it was replaced with rates per 1,000 patients and per 1,000 STAR-PU (age and sex adjusted).

---

## Dashboard

| Medicines | Antibiotics |
| --- | --- |
| ![Medicines](images/02_medicines.png) | ![Antibiotics](images/03_antibiotics.png) |

- **National overview:** KPI cards, medicine spend by ICB and average cost per item by ICB.
- **Medicines:** top 15 medicines by cost and a volume-versus-price scatter chart (log scales).
- **Antibiotics:** both measures side by side, coloured by review group, with an ICB filter and the list of 231 practices high on both.

The dashboard connects to Databricks through a serverless SQL warehouse using a read-only, 14-day personal access token (not stored in this repository).

---

## API

A FastAPI service serves the Gold tables (exported as CSV, so no Databricks credentials are needed):

| Endpoint | Returns |
| --- | --- |
| `GET /icbs` | All 36 ICBs, biggest medicine spend first |
| `GET /icbs/{icb_code}` | One ICB, e.g. `/icbs/QOP` (404 if not found) |
| `GET /medicines/top?limit=10` | Top medicines by cost, with share of national spend |
| `GET /antibiotics/flagged?icb=manchester` | Practices higher than expected on both antibiotic measures, optionally filtered by ICB |

Interactive documentation is generated automatically at `/docs`. Six pytest tests check the headline findings (36 ICBs, tirzepatide 9.42%, 231 flagged practices, 404 and 422 responses) and run on every push through GitHub Actions.

```
cd api
python -m venv .venv
.venv\Scripts\activate        # Windows; use source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
uvicorn main:app --reload     # then open http://127.0.0.1:8000/docs
pytest -v
```

Or run it in Docker, with nothing installed but Docker:

```
cd api
docker build -t nhs-prescribing-api .
docker run --rm -p 8000:8000 nhs-prescribing-api   # then open http://127.0.0.1:8000/app
```

A web page at `/app` uses the API to show any ICB's spend, cost per item and flagged practices.

---

## Tech stack

- **Databricks Free Edition:** serverless compute, Unity Catalog (catalog → schema → volume/table), Delta tables
- **PySpark:** `select`, `cast`, `when/otherwise`, `groupBy/agg`, `join`, `percentile_approx`, `approxQuantile`
- **Python:** `requests` (CKAN API, streaming downloads), `zipfile`
- **Power BI:** Databricks connector, DAX measures and calculated columns (`CALCULATE`, `DIVIDE`, `ALL`, `MEDIAN`, `SWITCH`), Top N filters
- **FastAPI and pandas:** path and query parameters, input validation, 404 handling
- **pytest and GitHub Actions:** automated tests on every push
- **Docker:** the API and web page packaged as a container

---

## Repository structure

```
nhs-prescribing-insights/
├── images/       Dashboard screenshots
├── notebooks/
│   ├── 01_explore_epd.ipynb      Explore the dataset through the NHSBSA API
│   ├── 02_bronze_ingest.ipynb    Download and load the raw file
│   ├── 03_silver_clean.ipynb     Profile, clean, type and validate
│   └── 04_gold.ipynb             Summary tables, list sizes and STAR-PU
├── powerbi/      nhs_prescribing_dashboard.pbix
├── api/
│   ├── main.py             FastAPI endpoints
│   ├── data/               Gold tables exported as CSV
│   ├── tests/test_main.py  pytest checks
│   └── requirements.txt
├── .github/workflows/tests.yml   Runs the tests on every push
└── README.md
```

## How to run it

1. Create a free Databricks Free Edition workspace.
2. Import the four notebooks and run them in order (`01` to `04`). Each notebook downloads its own data from the public NHS sources; nothing needs to be uploaded.
3. To open the dashboard, connect Power BI Desktop to your own SQL warehouse (Get data → Databricks) and load the three `gold_` tables.

---

## Data sources and caveats

- **NHS Business Services Authority, English Prescribing Dataset (EPD) with SNOMED codes**, October 2026. Covers prescriptions dispensed in the community in England. `ACTUAL_COST` does not include confidential national rebates.
- **NHS England, Patients Registered at a GP Practice**, snapshot at 1 October 2026. NHS England notes ongoing work to reduce list inflation.
- **STAR-PU weights** for oral antibacterials were last updated in 2013, and OpenPrescribing has stopped using STAR-PU, so both measures are shown side by side.
- October falls in flu season, so one month overstates vaccine spend relative to a full year.

Both datasets are published under the Open Government Licence.

---

*Built by Indrani Dey as a portfolio project.*
