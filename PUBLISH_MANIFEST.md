# Publish manifest, GitHub repo `germany-industrial-transition`

**Status: PREPARED, NOT PUBLISHED.** This manifest lists exactly what is to
be uploaded when the repo is created under https://github.com/rashedrana.
Prepared 2026-11-20. Repo description suggestion: "Germany's industrial
transition 1991–2024: manufacturing share fell 24.6% to 18.0% of GDP while
real output grew 33.7%, then fell 5.2% after 2018. World Bank WDI data,
Python + SQL, journal-format paper."
Topics suggestion: germany, manufacturing, deindustrialization,
data-analysis, python, sql, sqlite, econometrics, pandas, matplotlib,
open-data, world-bank.

## Upload these files

Root:
- `README.md`
- `requirements.txt`
- `.gitignore`

`data/`
- `data/wb_manuf_share_gdp.csv`
- `data/wb_industry_share_gdp.csv`
- `data/wb_manuf_va_const_usd.csv`
- `data/wb_industry_va_const_usd.csv`
- `data/wb_emp_industry_share.csv`
- `data/wb_emp_services_share.csv`
- `data/wb_emp_agri_share.csv`
- `data/wb_labour_force.csv`
- `data/wb_unemployment_rate.csv`
- `data/wb_gdp_per_capita_const_usd.csv`
- `data/wb_gdp_per_person_employed_ppp.csv`
- `data/wb_hightech_exports_share.csv`
- `data/wb_population.csv`
- `data/wb_cross_manuf_share_2023.csv`
- `data/wb_cross_gdp_pcap_ppp_2023.csv`
- `data/wb_countries.csv`
- `data/analysis_subset.csv`
- `data/sources.md`

`src/`
- `src/download_data.py`
- `src/analysis.py`
- `src/build_db.py`
- `src/figures.py`

`sql/`
- `sql/queries.sql`

`outputs/`
- `outputs/results.json`
- `outputs/germany_yearly.csv`
- `outputs/cross_country_2023.csv`
- `outputs/sql_results.md`
- `outputs/figures/fig1_manuf_share.png`
- `outputs/figures/fig2_manuf_va.png`
- `outputs/figures/fig3_industry_share.png`
- `outputs/figures/fig4_employment.png`
- `outputs/figures/fig5_productivity.png`
- `outputs/figures/fig6_va_per_worker.png`
- `outputs/figures/fig7_cross_country.png`
- `outputs/figures/fig8_hightech.png`

`paper/`, Markdown and Word sources only (**no PDF**, standing rule:
paper PDFs are never uploaded to GitHub)
- `paper/paper.md`
- `paper/paper_twocol.md`
- `paper/paper.docx`
- `paper/paper_twocol.docx`
- `paper/build_journal.py`

## Do NOT upload

- `paper/paper.pdf` (single-column paper PDF, kept locally only)
- `paper/paper_twocol.pdf` (two-column paper PDF, kept locally only)
- `.venv/` (virtual environment)
- `industry.db` (SQLite build artifact; regenerable via `src/build_db.py`,
  already covered by `.gitignore`)
- `__pycache__/`, `.DS_Store`
- `PUBLISH_MANIFEST.md` (this file; local working note)
