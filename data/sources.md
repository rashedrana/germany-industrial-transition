# Data sources

All series are from the World Bank's **World Development Indicators
(WDI)**, fetched in November 2026 through the public World Bank API
(`https://api.worldbank.org/v2/country/<ISO>/indicator/<CODE>?format=json`,
no key required). The WDI vintage used was last updated 2026-11-11
according to the API response. Raw downloads are in `data/wb_*.csv`;
the merged panel is `data/analysis_subset.csv`.

## Main panel (1991–2024)

Countries: Germany (DEU), France (FRA), Italy (ITA), Poland (POL),
United Kingdom (GBR), United States (USA), China (CHN), Japan (JPN),
EU-27 aggregate (EUU), world (WLD).

| File | WDI code | Indicator |
| --- | --- | --- |
| wb_manuf_share_gdp.csv | NV.IND.MANF.ZS | Manufacturing, value added (% of GDP) |
| wb_industry_share_gdp.csv | NV.IND.TOTL.ZS | Industry (incl. construction), value added (% of GDP) |
| wb_manuf_va_const_usd.csv | NV.IND.MANF.KD | Manufacturing, value added (constant 2015 US$) |
| wb_industry_va_const_usd.csv | NV.IND.TOTL.KD | Industry, value added (constant 2015 US$) |
| wb_emp_industry_share.csv | SL.IND.EMPL.ZS | Employment in industry (% of total employment) |
| wb_emp_services_share.csv | SL.SRV.EMPL.ZS | Employment in services (% of total employment) |
| wb_emp_agri_share.csv | SL.AGR.EMPL.ZS | Employment in agriculture (% of total employment) |
| wb_labour_force.csv | SL.TLF.TOTL.IN | Labour force, total |
| wb_unemployment_rate.csv | SL.UEM.TOTL.ZS | Unemployment, total (% of total labour force) |
| wb_gdp_per_capita_const_usd.csv | NY.GDP.PCAP.KD | GDP per capita (constant 2015 US$) |
| wb_gdp_per_person_employed_ppp.csv | SL.GDP.PCAP.EM.KD | GDP per person employed (constant 2017 PPP $) |
| wb_hightech_exports_share.csv | TX.VAL.TECH.MF.ZS | High-technology exports (% of manufactured exports) |
| wb_population.csv | SP.POP.TOTL | Population, total |

## Cross-country panel (2023)

- `wb_cross_manuf_share_2023.csv`, NV.IND.MANF.ZS for all countries, 2023.
- `wb_cross_gdp_pcap_ppp_2023.csv`, NY.GDP.PCAP.PP.KD (GDP per capita,
  PPP, constant 2021 international-$) for all countries, 2023.
- `wb_countries.csv`, World Bank country list, used to drop regional
  aggregates from the regression (region = "Aggregates"). Final
  regression sample: 183 countries.

## Coverage notes and gaps

- Poland's manufacturing-share series starts in 1995 and Japan's in
  1994; the United States' in 1997 and China's in 2004.
- Manufacturing value added in constant 2015 US$ is available for the
  United States, China and the world only for 2015 in this WDI vintage,
  so those three are excluded from the value-added level comparisons.
- High-technology exports are published only from 2007.
- Germany's manufacturing-share series starts in 1991 (first year of
  reunified Germany); its 1991 value (24.6%) is the highest in the
  series.

## Derived variables (computed in src/analysis.py)

- Industrial employment (millions) = labour force × (1 − unemployment
  rate) × industry employment share.
- Manufacturing value added per industrial worker = manufacturing value
  added (constant 2015 US$) ÷ industrial employment. Industry
  employment is a proxy for manufacturing employment, so this is an
  approximation and is labelled as such in the paper.
- Manufacturing value added per capita = manufacturing value added ÷
  population.
