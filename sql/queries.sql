-- Documented SQL queries on the Germany industrial-transition panel.
-- Table `panel`: one row per country-year, columns are the WDI series
-- (see src/download_data.py). Run with src/build_db.py; results are
-- written to outputs/sql_results.md.

-- Q1. Germany: manufacturing share of GDP, 1991–2024 (yearly series)
SELECT year, ROUND(manuf_share_gdp, 2) AS manuf_share_gdp_pct
FROM panel WHERE iso_code = 'DEU' ORDER BY year;

-- Q2. Germany: manufacturing value added in constant 2015 US$ by decade
-- (mean, peak year, and change from first to last year of each decade)
SELECT
  CASE WHEN year BETWEEN 1991 AND 1999 THEN '1990s'
       WHEN year BETWEEN 2000 AND 2009 THEN '2000s'
       WHEN year BETWEEN 2010 AND 2019 THEN '2010s'
       ELSE '2020s' END AS decade,
  ROUND(AVG(manuf_va_const_usd) / 1e9, 1) AS mean_manuf_va_bn_usd,
  ROUND(MAX(manuf_va_const_usd) / 1e9, 1) AS max_manuf_va_bn_usd,
  COUNT(*) AS years
FROM panel WHERE iso_code = 'DEU' GROUP BY decade ORDER BY decade;

-- Q3. Germany: the five largest single-year falls in manufacturing value added
SELECT year, pct_change FROM (
  SELECT year,
    ROUND((manuf_va_const_usd - LAG(manuf_va_const_usd) OVER (ORDER BY year))
          / LAG(manuf_va_const_usd) OVER (ORDER BY year) * 100, 1) AS pct_change
  FROM panel WHERE iso_code = 'DEU')
WHERE pct_change IS NOT NULL
ORDER BY pct_change ASC LIMIT 5;

-- Q4. Cross-country comparison, 2024: manufacturing share, industry share,
-- industry employment share and GDP per person employed
SELECT country,
  ROUND(manuf_share_gdp, 2) AS manuf_share_gdp_pct,
  ROUND(industry_share_gdp, 2) AS industry_share_gdp_pct,
  ROUND(emp_industry_share, 2) AS emp_industry_pct,
  ROUND(gdp_per_person_employed_ppp, 0) AS gdp_per_worker_ppp_usd
FROM panel WHERE year = 2024 AND iso_code IN
  ('DEU', 'FRA', 'ITA', 'POL', 'GBR', 'JPN', 'EUU')
ORDER BY manuf_share_gdp DESC;

-- Q5. Germany: employment structure, 1991 vs 2024
SELECT year,
  ROUND(emp_industry_share, 2) AS industry_pct,
  ROUND(emp_services_share, 2) AS services_pct,
  ROUND(emp_agri_share, 2) AS agriculture_pct
FROM panel WHERE iso_code = 'DEU' AND year IN (1991, 2024) ORDER BY year;

-- Q6. Germany: labour productivity (GDP per person employed, PPP) by decade
SELECT
  CASE WHEN year BETWEEN 1991 AND 1999 THEN '1990s'
       WHEN year BETWEEN 2000 AND 2009 THEN '2000s'
       WHEN year BETWEEN 2010 AND 2019 THEN '2010s'
       ELSE '2020s' END AS decade,
  ROUND(AVG(gdp_per_person_employed_ppp), 0) AS mean_gdp_per_worker_ppp_usd,
  ROUND((MAX(gdp_per_person_employed_ppp) / MIN(gdp_per_person_employed_ppp) - 1) * 100, 1)
    AS within_decade_change_pct
FROM panel WHERE iso_code = 'DEU' GROUP BY decade ORDER BY decade;

-- Q7. Germany: manufacturing value added per industrial worker, 1991 vs 2024
-- (industrial employment derived as labour force x (1 - unemployment) x
-- industry employment share; industry employment is a proxy for
-- manufacturing employment, so this is an approximation)
SELECT year,
  ROUND(manuf_va_const_usd /
    (labour_force * (1 - unemployment_rate / 100.0) * emp_industry_share / 100.0), 0)
    AS manuf_va_per_industrial_worker_usd
FROM panel WHERE iso_code = 'DEU' AND year IN (1991, 2000, 2010, 2020, 2024)
ORDER BY year;

-- Q8. Cross-country regression panel, 2023: manufacturing share by income
-- quartile (GDP per capita, PPP), does income predict the share?
SELECT income_quartile,
  COUNT(*) AS countries,
  ROUND(AVG(value_manuf), 2) AS mean_manuf_share_pct,
  ROUND(MIN(value_manuf), 2) AS min_manuf_share_pct,
  ROUND(MAX(value_manuf), 2) AS max_manuf_share_pct
FROM (SELECT NTILE(4) OVER (ORDER BY value_gdp) AS income_quartile,
             value_manuf FROM cross2023)
GROUP BY income_quartile ORDER BY income_quartile;

-- Q9. High-technology exports (% of manufactured exports), 2007 vs 2024
SELECT country,
  ROUND(MAX(CASE WHEN year = 2007 THEN hightech_exports_share END), 2) AS ht_2007_pct,
  ROUND(MAX(CASE WHEN year = 2024 THEN hightech_exports_share END), 2) AS ht_2024_pct,
  ROUND(MAX(CASE WHEN year = 2024 THEN hightech_exports_share END)
      - MAX(CASE WHEN year = 2007 THEN hightech_exports_share END), 2) AS change_pp
FROM panel WHERE iso_code IN
  ('DEU', 'FRA', 'ITA', 'POL', 'GBR', 'USA', 'CHN', 'JPN', 'EUU')
GROUP BY country ORDER BY ht_2024_pct DESC;
