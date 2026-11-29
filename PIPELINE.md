# ETL Pipeline — Germany's Industrial Transition

How the data behind this project (and its Power BI dashboard) gets from the
published sources to the files in this repository. The pipeline was
informal when the project was built — a download script, an analysis
script and a one-off build of the Power BI CSVs with no saved builder.
This document and `src/etl_pipeline.py` formalise it, so anyone can
rebuild every derived file from the source downloads in `data/` and
check the result.

## Overview

```
SOURCE                     EXTRACT                  TRANSFORM                LOAD
World Bank WDI       --->  download_data.py  --->   analysis.py        ---> data/analysis_subset.csv
(api.worldbank.org,                             etl_pipeline.py           outputs/results.json
 13 panel indicators)                                                    outputs/cross_country_2023.csv
World Bank WDI       --->  download_data.py  --->   etl_pipeline.py  ---> dashboard/powerbi/data/
2023 cross-country                                                       DimCountry(_Full).csv
(manuf. share +                                                         DimYear.csv, DimIndicator.csv
 GDP per capita PPP)                                                     FactCountryYear(_Full).csv
World Bank country   --->  download_data.py  --->   etl_pipeline.py  ---> FactIndicator(_Full).csv
list (261 entities)                                                      dashboard/powerbi/data/
```

| Stage | Tool | Input | Output |
|---|---|---|---|
| Source | World Bank World Development Indicators (WDI), accessed November 2026; vintage last updated 2026-11-11 per the API response | WDI API (`api.worldbank.org/v2/...`, no key required) | `data/wb_*.csv` (13 panel files), `data/wb_cross_*.csv`, `data/wb_countries.csv` |
| Extract | `src/download_data.py` | The WDI API | The files above, stored in `data/` |
| Transform (paper) | `src/analysis.py` | `data/wb_*.csv`, `data/wb_cross_*.csv`, `data/wb_countries.csv` | `data/analysis_subset.csv` (10 countries × 34 years, 340 rows), `outputs/results.json`, `outputs/cross_country_2023.csv`, `outputs/germany_yearly.csv` |
| Transform (model) | `src/etl_pipeline.py` | The same `data/` files (no network) | Star-schema CSVs in `dashboard/powerbi/data/` (see below) |
| Load (SQL) | `src/build_db.py` | `data/analysis_subset.csv`, `outputs/cross_country_2023.csv` | `industry.db` (SQLite, tables `panel` + `cross2023`), `outputs/sql_results.md` |
| Load (figures) | `src/figures.py` | `data/analysis_subset.csv`, `outputs/cross_country_2023.csv`, `outputs/results.json` | `outputs/figures/fig1–fig8.png` |
| Load (dashboard) | `dashboard/` build (template + data) | `data/analysis_subset.csv`, star-schema CSVs | `dashboard/index.html` (+ `dashboard/data.json`), `dashboard/powerbi/` |

## Rebuilding everything

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # pandas, numpy, statsmodels, matplotlib, ...
python src/download_data.py            # fetch the WDI downloads into data/ (needs network)
python src/etl_pipeline.py             # rebuild the star-schema CSVs (validates against the committed files)
python src/analysis.py                 # headline statistics -> outputs/results.json
python src/build_db.py                 # SQLite db + SQL results -> outputs/sql_results.md
python src/figures.py                  # figures 1-8 -> outputs/figures/
```

`python src/etl_pipeline.py --validate-only` rebuilds all nine derived
tables in memory and compares them with the committed files without writing
anything. Current result: **exact reproduction** — every table matches
with maximum absolute difference 0.0 (see the tolerances below).
A rebuild into a fresh directory
(`python src/etl_pipeline.py --out-dir /tmp/industry_etl_rebuild`)
is byte-for-byte identical to all nine committed files.

Verified with Python 3.12.3, pandas 3.1.1, numpy 2.5.5 (the repo `.venv`).

## Transform rules (star schema)

These rules were reverse-engineered from the committed files and verified
by `etl_pipeline.py --validate-only` on 2026-11-29:

- **Grain.** `FactCountryYear`: one row per country × year, 1991–2024
  (10 countries × 34 years = 340 rows). `FactIndicator`: one row per
  country × year × indicator, only where the value exists (4,870 rows).
  `FactCountryYear_Full`: one row per country, 2023 only (183 rows).
  `FactIndicator_Full`: the panel long table remapped onto the
  261-country dimension plus the 2023 cross-country rows (5,339 rows).
- **Inclusion rule — panel tables.** Unlike the Energy project, no
  country-year is dropped: all 340 panel cells enter
  `FactCountryYear`, and WDI gaps stay as missing values rather than
  being filled. That is why `ManufVA_bnUSD` is empty in 106 rows (the
  US, China and the world have constant-price manufacturing value added
  for 2015 only in this WDI vintage) and `HighTechExports_Pct` is empty
  in 160 rows (high-technology exports are published only from 2007).
  `FactIndicator` instead drops missing values: it has one row per
  existing value, so its per-indicator counts (305 for manufacturing
  share, 234 for manufacturing value added, 180 for high-tech exports)
  are exactly the non-missing counts of the panel.
- **Countries.** `DimCountry` keys follow the panel order in
  `src/analysis.py`: Germany 1, France 2, Italy 3, Poland 4, United
  Kingdom 5, United States 6, China 7, Japan 8, European Union 9,
  World 10. `DimCountry_Full` keys are alphabetical by ISO code
  (Aruba ABW = 1 … Zimbabwe ZWE = 261) over the 261 ISO-coded entities
  the 2023 cross-country pull returned. The five income-group rows in
  the cross files (High income, Low income, Lower middle income, Not
  classified, Upper middle income) have no ISO code and get no key.
  The other 35 entities in `data/wb_countries.csv` (e.g. AFR, HIC, LIC
  — IBRD/IDA classification aggregates) were not returned by the
  cross-country pull and are absent from the dimension. Country and
  region names come from `data/wb_countries.csv` with trailing spaces
  stripped (the raw file has e.g. "Latin America & Caribbean ").
- **Indicators.** Keys 1–13 are the thirteen WDI panel indicators, in
  the order of `src/download_data.py` (`NV.IND.MANF.ZS` = 1 …
  `SP.POP.TOTL` = 13). Keys 14–16 are derived (see below). Key 17 is
  GDP per capita PPP (constant 2021 international-$,
  `NY.GDP.PCAP.PP.KD`) — it exists only in the 2023 cross-section, so
  it appears only in `FactIndicator_Full`.
- **Derived indicators (keys 14–16), exactly as in the paper
  (`src/analysis.py`):**
  - Industrial employment (millions) = labour force ×
    (1 − unemployment rate) × industry employment share. All 340
    panel cells have it.
  - Manufacturing VA per industrial worker = manufacturing value added
    (constant 2015 US$) ÷ industrial employment. Industry employment is
    used as a proxy for manufacturing employment, so this is an
    **approximation** and is labelled as such in the paper, the
    dashboard and the data dictionary. Only the 234 cells with
    manufacturing value added have it.
  - Manufacturing VA per capita = manufacturing value added ÷
    population. Also 234 rows.
- **2023 cross-section (regression sample).** `FactCountryYear_Full`
  is not the raw cross pull: it applies the paper's regression-sample
  filter (`src/analysis.py`, Finding 8) — both indicators present,
  real countries only (World Bank region ≠ "Aggregates"), GDP per
  capita PPP > 0. That turns the 228 entities with a manufacturing
  share and the 241 with GDP per capita PPP into the 183-country
  sample. `FactIndicator_Full` instead carries the raw cross rows for
  all 261 dimension countries (228 for indicator 1, 241 for
  indicator 17).
- **Rounding.** `FactCountryYear`: shares and value added in $bn to
  2 dp, industrial employment / labour force / population in millions
  to 3 dp, GDP per worker and GDP per capita to 0 dp.
  `FactCountryYear_Full`: manufacturing share to 2 dp, GDP per capita
  PPP to 0 dp. `FactIndicator` / `FactIndicator_Full`: `Value` to
  4 dp. `data/analysis_subset.csv` keeps full precision.
  The 4 dp rounding uses Python's builtin `round()`, not pandas
  `.round()`: pandas rounds by scaling (×10⁴, round, ÷10⁴), which
  moves two industry-VA values by 1 float64 ULP — China 2012
  (3,685,734,798,264.65) and World 2010 (17,145,467,958,459.0).
  With Python's `round()` the rebuild is exact on all 4,870 rows.
- **Known quirk — 9 duplicated rows in `FactIndicator_Full`.** The
  panel long table and the cross-country pull overlap for 2023,
  indicator 1: the 9 panel countries with 2023 manufacturing-share
  data (everyone except the US, whose series ends in 2021) appear
  twice — once from the panel, once from the cross pull — with
  identical values (e.g. Germany 2023: 18.9403 twice). The original
  one-off build concatenated the two sources without de-duplicating,
  and this pipeline reproduces that exactly (5,339 rows, duplicates
  included) so the file validates. A Power BI model built on
  `FactIndicator_Full` should de-duplicate or filter to one source
  for 2023 indicator 1; `validate()` reports the duplicate count and
  fails if it is not 9.

## Verified row counts

| Table | Rows | Grain |
|---|---|---|
| `data/analysis_subset.csv` | 340 | 10 countries × 34 years, wide (13 indicators) |
| `dashboard/powerbi/data/DimCountry.csv` | 10 | country (panel) |
| `dashboard/powerbi/data/DimCountry_Full.csv` | 261 | country / aggregate (cross-section) |
| `dashboard/powerbi/data/DimYear.csv` | 34 | year, 1991–2024 |
| `dashboard/powerbi/data/DimIndicator.csv` | 17 | indicator (13 WDI + 3 derived + 1 cross-only) |
| `dashboard/powerbi/data/FactCountryYear.csv` | 340 | country × year |
| `dashboard/powerbi/data/FactIndicator.csv` | 4,870 | country × year × indicator (existing values only) |
| `dashboard/powerbi/data/FactCountryYear_Full.csv` | 183 | country, 2023 regression sample |
| `dashboard/powerbi/data/FactIndicator_Full.csv` | 5,339 | country × year × indicator (panel + 2023 cross-section) |

Total fact rows: 340 + 4,870 + 183 + 5,339 = **10,732**.

## Coverage gaps (real WDI gaps, kept as missing — never filled)

- Manufacturing share starts 1995 (Poland), 1994 (Japan), 1997 (US),
  2004 (China); Germany's series starts 1991 (first year of reunified
  Germany). 35 of 340 panel cells have no manufacturing share.
- Constant-price manufacturing value added exists for the US, China
  and the world for 2015 only in this WDI vintage — 106 of 340 cells
  have no manufacturing VA, so those three are excluded from the
  value-added level comparisons (dashboard Q10).
- Industry value added is missing in 41 cells; industry share in 16.
- High-technology exports start 2007 — 160 of 340 cells are empty.
- Employment shares, labour force, unemployment, GDP per capita,
  GDP per worker and population are complete (340 of 340).

## Known rounding notes (documented, not hidden)

- `FactCountryYear` stores manufacturing value added to 2 dp, so
  Germany 2024 reads $710.83bn there while `outputs/results.json`
  (1 dp) and the paper cite $710.8bn; 1991 reads $531.70bn vs $531.7bn
  cited. The 2 dp values round to the cited 1 dp values.
- `FactIndicator` keeps 4 dp: Germany's industrial employment 1991 is
  14.5317m there vs 14.532m (3 dp) in `FactCountryYear` and 14.53m
  (2 dp) in `results.json` — the same number at different precisions.
- The two industry-VA values above ~1e12 (China 2012, World 2010)
  cannot be represented to 4 dp in float64 (1 ULP ≈ 0.0005–0.002 at
  that magnitude); the committed values are the nearest floats to the
  4 dp decimals, and the pipeline reproduces them exactly with
  Python's `round()`.

## What this pipeline is not

There is no scheduled job, no incremental load and no data warehouse
here: the sources are static WDI downloads, and a full rebuild from
the raw files takes seconds. This script rebuilds the paper extract
and the star-schema CSVs only — it does not rebuild `industry.db`
(`src/build_db.py`), `outputs/results.json` (`src/analysis.py`), the
figures (`src/figures.py`) or the web dashboard (`dashboard/`). If the
WDI files are re-downloaded in a later vintage, re-run the pipeline
and check `etl_pipeline.py --validate-only` — the validation step
exists precisely to catch silent source revisions (a new vintage will
change values, and the check will say so rather than silently
passing).
