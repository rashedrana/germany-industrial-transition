# Data Dictionary — Germany Industrial Transition (Power BI model)

Star-schema tables in `dashboard/powerbi/data/`. Two sizes of each fact
and country table exist: the 10-country panel (1991–2024) and the full
dataset (`*_Full.csv`, 261 countries for the dimension, 183 countries
for the 2023 cross-section). `FactCountryYear` stores rounded values
(shares and value added in $bn to 2 dp, employment / labour force /
population in millions to 3 dp, GDP per worker / per capita to 0 dp);
`FactIndicator` / `FactIndicator_Full` keep `Value` to 4 dp. See
`PIPELINE.md` for how every file is built and validated, and
`src/etl_pipeline.py` for the builder.

Source: World Bank World Development Indicators (WDI), accessed
November 2026 (vintage last updated 2026-11-11). Licence of the source
data: CC BY 4.0 (World Bank Open Data Terms of Use).

## Model

```
DimCountry (CountryKey) ──> FactCountryYear     <── DimYear (YearKey)
DimCountry (CountryKey) ──> FactIndicator       <── DimYear (YearKey)
DimIndicator (IndicatorKey) ──> FactIndicator
DimCountry_Full (CountryKey) ──> FactCountryYear_Full <── DimYear (YearKey)
DimCountry_Full (CountryKey) ──> FactIndicator_Full   <── DimYear (YearKey)
DimIndicator (IndicatorKey) ──> FactIndicator_Full
```

## DimCountry / DimCountry_Full — country dimension

| Column | Type | Description |
|---|---|---|
| CountryKey | integer, PK | Surrogate key. Panel file: the panel order (Germany = 1, France = 2, Italy = 3, Poland = 4, United Kingdom = 5, United States = 6, China = 7, Japan = 8, European Union = 9, World = 10). Full file: alphabetical by ISO code (Aruba ABW = 1 … Zimbabwe ZWE = 261). |
| Country | text | Country / aggregate name as in the World Bank country list (`data/wb_countries.csv`). |
| ISO_Code | text | ISO 3166-1 alpha-3 code (e.g. DEU). The European Union aggregate is EUU, the world aggregate is WLD. |
| Region | text | World Bank region. The panel's EU aggregate and World aggregate are "Aggregates". |

Rows: 10 (panel) / 261 (full). The full dimension holds the 261
ISO-coded entities the 2023 cross-country pull returned. Region mix:
Europe & Central Asia 58 · Sub-Saharan Africa 48 · Aggregates 44 ·
Latin America & Caribbean 42 · East Asia & Pacific 37 · Middle East,
North Africa, Afghanistan & Pakistan 23 · South Asia 6 · North
America 3. The 35 remaining entities in `data/wb_countries.csv` (e.g.
AFR, HIC, LIC — IBRD/IDA classification aggregates) were not returned
by the cross-country pull and are absent; the five income-group rows in
the cross files (High income, Low income, Lower middle income, Not
classified, Upper middle income) have no ISO code and get no key.

## DimYear — year dimension

| Column | Type | Description |
|---|---|---|
| YearKey | integer, PK | The year itself (1991–2024). |
| Year | integer | Calendar year. |
| Decade | text | Decade band (`1990s`, `2000s`, `2010s`, `2020s`). |

Rows: 34.

## DimIndicator — indicator dimension

| Column | Type | Description |
|---|---|---|
| IndicatorKey | integer, PK | 1–17 (see table below). |
| Indicator | text | Indicator name. |
| IndicatorCode | text | WDI code, or `derived` for keys 14–16. |
| Category | text | Structure · Output · Employment · Income & productivity · Trade & technology · Context. |
| Unit | text | Unit of `Value` in the fact tables. |

Rows: 17.

| Key | Indicator | Code | Category | Unit |
|---|---|---|---|---|
| 1 | Manufacturing value added (% of GDP) | NV.IND.MANF.ZS | Structure | % of GDP |
| 2 | Industry value added (% of GDP) | NV.IND.TOTL.ZS | Structure | % of GDP |
| 3 | Manufacturing value added (constant 2015 US$) | NV.IND.MANF.KD | Output | constant 2015 US$ |
| 4 | Industry value added (constant 2015 US$) | NV.IND.TOTL.KD | Output | constant 2015 US$ |
| 5 | Employment in industry (% of total) | SL.IND.EMPL.ZS | Employment | % of employment |
| 6 | Employment in services (% of total) | SL.SRV.EMPL.ZS | Employment | % of employment |
| 7 | Employment in agriculture (% of total) | SL.AGR.EMPL.ZS | Employment | % of employment |
| 8 | Labour force, total | SL.TLF.TOTL.IN | Employment | persons |
| 9 | Unemployment rate (% of labour force) | SL.UEM.TOTL.ZS | Employment | % |
| 10 | GDP per capita (constant 2015 US$) | NY.GDP.PCAP.KD | Income & productivity | constant 2015 US$ |
| 11 | GDP per person employed (constant 2017 PPP $) | SL.GDP.PCAP.EM.KD | Income & productivity | constant 2017 PPP $ |
| 12 | High-tech exports (% of manufactured exports) | TX.VAL.TECH.MF.ZS | Trade & technology | % of manufactured exports |
| 13 | Population, total | SP.POP.TOTL | Context | persons |
| 14 | Industrial employment (derived) | derived | Employment | millions of persons |
| 15 | Manufacturing VA per industrial worker (derived) | derived | Income & productivity | constant 2015 US$ |
| 16 | Manufacturing VA per capita (derived) | derived | Income & productivity | constant 2015 US$ |
| 17 | GDP per capita, PPP (constant 2021 intl $) | NY.GDP.PCAP.PP.KD | Income & productivity | constant 2021 intl $ |

Keys 1–13 are the WDI panel indicators. Keys 14–16 are derived in
data prep (see `FactIndicator` below). Key 17 exists only in the 2023
cross-section, so it appears only in `FactIndicator_Full`.

## FactCountryYear — country-year indicators (panel)

Grain: one row per country × year, 1991–2024 (10 × 34 = 340 rows). No
row is dropped: WDI gaps stay as missing values (empty cells), never
filled — see the coverage notes below and in `PIPELINE.md`.

| Column | Type | Source / derivation | Notes |
|---|---|---|---|
| CountryKey | integer, FK → DimCountry | Panel order | Germany = 1 … World = 10. |
| YearKey | integer, FK → DimYear | Year | 1991–2024. |
| ManufShare_Pct | float, % of GDP, 2 dp | NV.IND.MANF.ZS | Germany 1991: 24.62, 2024: 18.01. Empty in 35 rows (series start late: Poland 1995, Japan 1994, US 1997, China 2004). |
| IndustryShare_Pct | float, % of GDP, 2 dp | NV.IND.TOTL.ZS | Germany 1991: 33.27, 2024: 25.62. Empty in 16 rows. |
| ManufVA_bnUSD | float, bn constant 2015 US$, 2 dp | NV.IND.MANF.KD ÷ 1e9 | Germany 1991: 531.70, 2024: 710.83 (the paper cites $531.7bn / $710.8bn at 1 dp). Empty in 106 rows — the US, China and the world have this series for 2015 only in this WDI vintage. |
| IndustryVA_bnUSD | float, bn constant 2015 US$, 2 dp | NV.IND.TOTL.KD ÷ 1e9 | Germany 1991: 798.61. Empty in 41 rows. |
| EmpIndustry_Pct | float, % of employment, 2 dp | SL.IND.EMPL.ZS | Germany 1991: 38.43, 2024: 26.29. Complete. |
| EmpServices_Pct | float, % of employment, 2 dp | SL.SRV.EMPL.ZS | Germany 1991: 57.92, 2024: 72.62. Complete. |
| EmpAgri_Pct | float, % of employment, 2 dp | SL.AGR.EMPL.ZS | Germany 1991: 3.64, 2024: 1.09. Complete. |
| IndustrialEmployment_m | float, millions of persons, 3 dp | Derived: labour force × (1 − unemployment rate) × industry employment share ÷ 1e6 | Germany 1991: 14.532, 2024: 11.124. Complete. |
| GDPperWorker_PPP | float, constant 2017 PPP $, 0 dp | SL.GDP.PCAP.EM.KD | Germany 1991: 93525, 2024: 123669. Complete. |
| GDPperCapita_USD | float, constant 2015 US$, 0 dp | NY.GDP.PCAP.KD | Germany 1991: 31057. Complete. |
| HighTechExports_Pct | float, % of manufactured exports, 2 dp | TX.VAL.TECH.MF.ZS | Published only from 2007 — empty in 160 rows. Germany 2024: 17.98. |
| Unemployment_Pct | float, %, 2 dp | SL.UEM.TOTL.ZS | Germany 1991: 5.32. Complete. |
| LabourForce_m | float, millions of persons, 3 dp | SL.TLF.TOTL.IN ÷ 1e6 | Germany 1991: 39.934. Complete. |
| Population_m | float, millions of persons, 3 dp | SP.POP.TOTL ÷ 1e6 | Germany 1991: 80.014. Complete. |

Rows: 340.

## FactIndicator — indicator values, long form (panel)

Grain: one row per country × year × indicator, only where the value
exists. Missing WDI values produce no row (unlike
`FactCountryYear`, which keeps the cell empty).

| Column | Type | Description |
|---|---|---|
| CountryKey | integer, FK → DimCountry | Country (panel key). |
| YearKey | integer, FK → DimYear | Year. |
| IndicatorKey | integer, FK → DimIndicator | Indicator (keys 1–16 only — key 17 is cross-section only). |
| Value | float, 4 dp | Indicator value, in the unit of `DimIndicator[Unit]`. WDI values are stored as published; derived values are computed as below. |

Rows: 4,870. Rows per indicator key: 1: 305 · 2: 324 · 3: 234 ·
4: 299 · 5: 340 · 6: 340 · 7: 340 · 8: 340 · 9: 340 · 10: 340 ·
11: 340 · 12: 180 · 13: 340 · 14: 340 · 15: 234 · 16: 234.
(The counts are exactly the non-missing counts of the panel: e.g.
key 1 has 305 rows because 35 panel cells have no manufacturing
share; key 12 has 180 because high-tech exports start in 2007.)

Derived indicators, computed exactly as in the paper
(`src/analysis.py`):
- **Key 14 — Industrial employment (millions)** = labour force ×
  (1 − unemployment rate) × industry employment share ÷ 1e6.
  Germany 1991: 14.5317.
- **Key 15 — Manufacturing VA per industrial worker** =
  manufacturing value added (constant 2015 US$) ÷ industrial
  employment. Industry employment is a proxy for manufacturing
  employment, so this is an **approximation** and is labelled as such
  in the paper. Germany 1991: 36588.8641, 2024: 63899.7843.
- **Key 16 — Manufacturing VA per capita** = manufacturing value
  added ÷ population. Germany 1991: 6645.0942, 2024: 8511.2622.

## FactCountryYear_Full — 2023 cross-section

Grain: one row per country, 2023 only. This is the paper's regression
sample (183 countries), not the raw cross-country pull: both
indicators present, real countries only (World Bank region ≠
"Aggregates"), GDP per capita PPP > 0. The raw pull has 228 entities
with a manufacturing share and 241 with GDP per capita PPP.

| Column | Type | Description |
|---|---|---|
| CountryKey | integer, FK → DimCountry_Full | Country (full-dimension key; Germany = 56). |
| YearKey | integer, FK → DimYear | Always 2023. |
| ManufShare_Pct | float, % of GDP, 2 dp | Manufacturing value added (% of GDP), 2023 (`NV.IND.MANF.ZS`). Germany: 18.94. Top of the sample: Puerto Rico 43.69. |
| GDPperCapita_PPP2021 | float, constant 2021 intl $, 0 dp | GDP per capita, PPP (`NY.GDP.PCAP.PP.KD`). Germany: 63140. |

Rows: 183.

## FactIndicator_Full — indicator values, long form (panel + cross-section)

Grain: one row per country × year × indicator. Composition: the
4,870 `FactIndicator` rows remapped onto `DimCountry_Full` keys,
plus the 2023 cross-country rows — 228 for indicator 1
(manufacturing share) and 241 for indicator 17 (GDP per capita PPP).

| Column | Type | Description |
|---|---|---|
| CountryKey | integer, FK → DimCountry_Full | Country (full-dimension key). |
| YearKey | integer, FK → DimYear | Year (1991–2024 for panel rows, 2023 for cross-section rows). |
| IndicatorKey | integer, FK → DimIndicator | Indicator (keys 1–17). |
| Value | float, 4 dp | Indicator value, in the unit of `DimIndicator[Unit]`. |

Rows: 5,339. Rows per indicator key: 1: 533 · 2: 324 · 3: 234 ·
4: 299 · 5: 340 · 6: 340 · 7: 340 · 8: 340 · 9: 340 · 10: 340 ·
11: 340 · 12: 180 · 13: 340 · 14: 340 · 15: 234 · 16: 234 · 17: 241.

**Known quirk — 9 duplicated rows.** For 2023, indicator 1, the 9
panel countries with data (everyone except the US, whose series ends
in 2021) appear twice with identical values — once from the panel
remap, once from the cross-country pull (e.g. Germany 2023: 18.9403
twice). The original build concatenated the two sources without
de-duplicating, and the pipeline reproduces that exactly so the file
validates (5,339 rows including the 9 duplicates). A Power BI model
built on this table should de-duplicate or filter to one source for
2023 indicator 1.

## Related files

| File | Contents |
|---|---|
| `data/analysis_subset.csv` | The same 10 countries × 34 years in WDI's wide format (the paper's working extract, 340 rows, full precision). |
| `data/wb_*.csv` (13 files) | The raw WDI panel downloads (340 rows each: 10 countries × 34 years). |
| `data/wb_cross_manuf_share_2023.csv`, `data/wb_cross_gdp_pcap_ppp_2023.csv` | The raw 2023 cross-country pulls (266 rows each: 261 ISO-coded entities + 5 income groups without ISO codes). |
| `data/wb_countries.csv` | The World Bank country list (296 entities) used for names, regions and the regression-sample filter. |
| `data/sources.md` | Source table (WDI code per file) and coverage notes. |
| `industry.db` | SQLite database built from `data/analysis_subset.csv` + `outputs/cross_country_2023.csv` (`src/build_db.py`). |
| `sql/queries.sql` | SQL queries over `industry.db` (paper questions). |
| `dashboard/powerbi/queries.sql` | SQL queries answering the dashboard's business questions (QUESTIONS.md) over this star schema, with results in `dashboard/powerbi/sql_results.md`. |
| `outputs/results.json` | Headline statistics computed by `src/analysis.py` (all numbers in the paper/README come from here). |
| `outputs/cross_country_2023.csv` | The 183-country regression sample (built by `src/analysis.py`). |
| `dashboard/powerbi/QUESTIONS.md` | The 19 business questions and their verified answers. |
| `dashboard/powerbi/DAX_measures.md` | DAX measures for the Power BI report. |
| `dashboard/powerbi/model_diagram.md` | Star-schema diagram and relationships. |
| `PIPELINE.md` | How every file above is built, validated and rebuilt. |
| `src/etl_pipeline.py` | The builder/validator for this star schema. |
