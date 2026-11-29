-- ============================================================================
-- queries.sql -- Business-question SQL for the Germany Industrial Transition
-- dashboard (powerbi/QUESTIONS.md, Q1-Q19)
--
-- Dataset: World Bank World Development Indicators (WDI), accessed
-- November 2026. Star schema, one CSV per table in powerbi/data/ :
--   FactCountryYear       (country x year: the 10-country panel 1991-2024,
--                          340 rows, headline measures incl. derived
--                          industrial employment)
--   FactIndicator         (country x year x indicator: the panel long
--                          table, 4,870 rows, 17 indicators)
--   FactCountryYear_Full  (country x year: the 2023 cross-section,
--                          183 countries, manufacturing share + GDP per
--                          capita PPP, constant 2021 intl $)
--   FactIndicator_Full    (country x year x indicator: all 261 dimension
--                          countries, 5,339 rows)
--   DimCountry            (10 panel countries, CountryKey 1-10)
--   DimCountry_Full       (261 countries and aggregates)
--   DimYear               (1991-2024, with decade band)
--   DimIndicator          (17 indicators: 13 WDI + GDP per capita PPP +
--                          3 derived)
--
-- PORTABILITY: standard SQL only, runs unchanged in DuckDB and SQLite.
--   * Every numeric CSV column is wrapped in CAST(... AS REAL). SQLite
--     .import stores CSV values as TEXT, DuckDB read_csv_auto infers
--     DOUBLE, and the CAST is a no-op there, so the same file works in
--     both engines. YearKey is compared as CAST(... AS INTEGER) for the
--     same reason.
--   * No engine-only functions are used (no sqrt, no corr, no log, no
--     DuckDB-only or SQLite-only helpers). RANK, NTILE, CTEs, CASE
--     pivots and UNION ALL are standard SQL.
--   * Missing values are empty strings in the CSVs, so CAST('' AS REAL)
--     is 0.0 in SQLite. Every query that ranks or averages a share
--     therefore filters with ManufShare_Pct <> '' first, so a missing
--     value is never read as zero. (The United States has a 2024 row
--     with no manufacturing share in this WDI vintage.)
--
-- LOADING THE CSVs
--   DuckDB (from the repo root):
--     CREATE TABLE FactCountryYear AS
--       SELECT * FROM read_csv_auto('dashboard/powerbi/data/FactCountryYear.csv');
--     ... and the same for FactIndicator, FactCountryYear_Full,
--     FactIndicator_Full, DimCountry, DimCountry_Full, DimYear and
--     DimIndicator.
--   SQLite (sqlite3 CLI, from the repo root):
--     .mode csv
--     .import --skip 1 dashboard/powerbi/data/FactCountryYear.csv FactCountryYear
--     ... and the same for the other seven files. (Without --skip 1 the
--     header row is imported as data, so delete it afterwards.)
--
-- VERIFIED NUMBERS: every expected value is stated in a comment above its
-- query and comes from powerbi/QUESTIONS.md or outputs/results.json. The
-- results were run against the CSVs in SQLite and recorded in
-- powerbi/sql_results.md.
--
-- NOTES ON TWO QUERIES
--   * Q6 (waterfall): the deltas are computed from FactIndicator,
--     IndicatorKey 3 (manufacturing value added, constant 2015 US$),
--     which carries the full-precision dollar values. The wide table
--     FactCountryYear.ManufVA_bnUSD carries the same series rounded to
--     two decimals, and two of the six sub-period deltas sit exactly on
--     a 0.1 rounding boundary there (2000-2008: 631.44 - 539.29 = 92.15,
--     2009-2018: 749.61 - 505.66 = 243.95), so the rounded table gives
--     92.2 and 243.9 while the published figures are 92.1 and 244.0.
--     From the full-precision long table the six deltas reproduce the
--     published Q6 figures exactly. The endpoint values agree in both
--     tables (531.7, 539.3, 631.4, 505.7, 749.6, 754.6, 710.8 $bn).
--   * Q11 (scatter): the paper's regression is manufacturing share on
--     the NATURAL LOG of GDP per capita PPP (slope 0.547 pp per log
--     point, intercept 6.16, R-squared 0.008), and a logarithm is not
--     standard SQL, so the slope and R-squared are NOT computed here.
--     They are stated in sql_results.md and were checked in Python
--     (Germany: predicted 12.2% at $63,140 per capita, actual 18.9%,
--     residual +6.7 pp). The quartile breakdown below IS computed in
--     SQL and tells the same story without a logarithm.
-- ============================================================================


-- Q1 -- Germany manufacturing share and output, 1991-2024 (the KPI-card
-- series behind the line chart).
-- Expected (QUESTIONS.md Q1, Q3): share 24.6% in 1991 -> 18.0% in 2024,
-- output $531.7bn -> $710.8bn. The share troughed at 17.3% in the 2009
-- crisis year.
SELECT
    CAST(f.YearKey AS INTEGER) AS year,
    ROUND(CAST(f.ManufShare_Pct AS REAL), 1) AS manuf_share_pct,
    ROUND(CAST(f.ManufVA_bnUSD AS REAL), 1) AS manuf_output_bn_usd
FROM FactCountryYear AS f
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
ORDER BY CAST(f.YearKey AS INTEGER);


-- Q3 -- Germany manufacturing output by decade (decade means).
-- Expected (QUESTIONS.md Q14): decade mean shares 21.0% (1991-99) ->
-- 19.7% (2000s) -> 19.9% (2010s) -> 18.5% (2020-24). The output means
-- below are computed from the same rows: the decade means rise even as
-- the share falls -- share down, output up.
SELECT
    y.Decade AS decade,
    COUNT(*) AS n_years,
    ROUND(AVG(CAST(f.ManufShare_Pct AS REAL)), 1) AS mean_share_pct,
    ROUND(AVG(CAST(f.ManufVA_bnUSD AS REAL)), 1) AS mean_output_bn_usd
FROM FactCountryYear AS f
JOIN DimYear AS y
    ON y.YearKey = f.YearKey
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
GROUP BY y.Decade
ORDER BY MIN(CAST(f.YearKey AS INTEGER));


-- Q3 (continued) -- Peak manufacturing output year for Germany.
-- Expected (QUESTIONS.md Q3): peak $754.6bn in 2022, slipping -5.8%
-- since (to $710.8bn in 2024).
SELECT
    CAST(f.YearKey AS INTEGER) AS year,
    ROUND(CAST(f.ManufVA_bnUSD AS REAL), 1) AS manuf_output_bn_usd
FROM FactCountryYear AS f
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
ORDER BY CAST(f.ManufVA_bnUSD AS REAL) DESC
LIMIT 1;


-- Q6 -- Waterfall sub-period deltas in manufacturing value added,
-- Germany, constant 2015 US$bn. Computed from FactIndicator,
-- IndicatorKey 3 (manufacturing value added, constant 2015 US$), in
-- full-precision dollars divided by 1e9 -- see the header note.
-- Expected (QUESTIONS.md Q6): 1991-2000 +7.6, 2000-2008 +92.1,
-- 2008-2009 -125.8, 2009-2018 +244.0, 2018-2022 +5.0, 2022-2024 -43.8.
-- Net 1991->2024: +179.1.
WITH v AS (
    SELECT
        CAST(YearKey AS INTEGER) AS y,
        CAST(Value AS REAL) / 1000000000.0 AS vbn
    FROM FactIndicator
    WHERE CountryKey = 1
      AND IndicatorKey = 3
      AND CAST(YearKey AS INTEGER) IN (1991, 2000, 2008, 2009, 2018, 2022, 2024)
)
SELECT
    ROUND((SELECT vbn FROM v WHERE y = 2000) - (SELECT vbn FROM v WHERE y = 1991), 1)
        AS delta_1991_2000,
    ROUND((SELECT vbn FROM v WHERE y = 2008) - (SELECT vbn FROM v WHERE y = 2000), 1)
        AS delta_2000_2008,
    ROUND((SELECT vbn FROM v WHERE y = 2009) - (SELECT vbn FROM v WHERE y = 2008), 1)
        AS delta_2008_2009,
    ROUND((SELECT vbn FROM v WHERE y = 2018) - (SELECT vbn FROM v WHERE y = 2009), 1)
        AS delta_2009_2018,
    ROUND((SELECT vbn FROM v WHERE y = 2022) - (SELECT vbn FROM v WHERE y = 2018), 1)
        AS delta_2018_2022,
    ROUND((SELECT vbn FROM v WHERE y = 2024) - (SELECT vbn FROM v WHERE y = 2022), 1)
        AS delta_2022_2024,
    ROUND((SELECT vbn FROM v WHERE y = 2024) - (SELECT vbn FROM v WHERE y = 1991), 1)
        AS net_1991_2024;


-- Q7 -- Manufacturing-share ranking, 2024, panel countries with 2024 data.
-- Expected (QUESTIONS.md Q7): #3 of the 9 panel countries with 2024 data
-- -- China 24.8%, Japan 18.8%, Germany 18.0%, Poland 16.1%, Italy 15.1%,
-- World 14.9%, EU 14.3%, France 9.6%, UK 8.0%. (The US series has no
-- 2024 value in this WDI vintage, so it is excluded by the <> '' filter.)
SELECT
    RANK() OVER (ORDER BY CAST(f.ManufShare_Pct AS REAL) DESC) AS rank,
    c.Country AS country,
    ROUND(CAST(f.ManufShare_Pct AS REAL), 1) AS manuf_share_pct_2024
FROM FactCountryYear AS f
JOIN DimCountry AS c
    ON c.CountryKey = f.CountryKey
WHERE CAST(f.YearKey AS INTEGER) = 2024
  AND f.ManufShare_Pct <> ''
ORDER BY rank;


-- Q8 / Q17 -- Manufacturing-share change, first available year ->
-- latest available year, percentage points, sorted ascending.
-- Expected (QUESTIONS.md Q8, Q17): the UK fell most (-8.2 pp since 1991),
-- then China (-6.7 pp since 2004) and Germany (-6.6 pp since 1991).
-- Poland lost least (-3.2 pp since 1995). Every panel country lost share.
-- The US latest year is 2021 (no 2024 value): -5.6 pp since 1997.
WITH firsts AS (
    SELECT CountryKey, MIN(CAST(YearKey AS INTEGER)) AS first_year
    FROM FactCountryYear
    WHERE ManufShare_Pct <> ''
    GROUP BY CountryKey
),
lasts AS (
    SELECT CountryKey, MAX(CAST(YearKey AS INTEGER)) AS latest_year
    FROM FactCountryYear
    WHERE ManufShare_Pct <> ''
    GROUP BY CountryKey
)
SELECT
    c.Country AS country,
    f0.first_year AS first_year,
    ROUND(CAST(a.ManufShare_Pct AS REAL), 1) AS first_share_pct,
    l0.latest_year AS latest_year,
    ROUND(CAST(b.ManufShare_Pct AS REAL), 1) AS latest_share_pct,
    ROUND(CAST(b.ManufShare_Pct AS REAL) - CAST(a.ManufShare_Pct AS REAL), 1)
        AS change_pp
FROM DimCountry AS c
JOIN firsts AS f0
    ON f0.CountryKey = c.CountryKey
JOIN lasts AS l0
    ON l0.CountryKey = c.CountryKey
JOIN FactCountryYear AS a
    ON a.CountryKey = c.CountryKey
   AND CAST(a.YearKey AS INTEGER) = f0.first_year
JOIN FactCountryYear AS b
    ON b.CountryKey = c.CountryKey
   AND CAST(b.YearKey AS INTEGER) = l0.latest_year
ORDER BY change_pp;


-- Q11 -- Cross-section size: how many countries are in the 2023 scatter?
-- Expected (QUESTIONS.md Q11, results.json cross_n): 183 countries.
SELECT
    COUNT(*) AS countries_in_2023_cross_section
FROM FactCountryYear_Full
WHERE CAST(YearKey AS INTEGER) = 2023;


-- Q11 (continued) -- Cross-section 2023 by income quartile: NTILE(4)
-- over GDP per capita PPP (constant 2021 intl $), with the mean
-- manufacturing share in each quartile.
-- Expected (QUESTIONS.md Q11): income explains almost none of the
-- variation (R-squared 0.008, paper's regression) -- the quartile means
-- below are nearly flat (10.0% / 11.9% / 11.6% / 12.3%), so a rich
-- country does not have to de-industrialise. The four quartile counts
-- sum to 183, the cross-section size above.
WITH q AS (
    SELECT
        CAST(ManufShare_Pct AS REAL) AS share,
        CAST(GDPperCapita_PPP2021 AS REAL) AS gdppc,
        NTILE(4) OVER (ORDER BY CAST(GDPperCapita_PPP2021 AS REAL)) AS quartile
    FROM FactCountryYear_Full
    WHERE CAST(YearKey AS INTEGER) = 2023
)
SELECT
    quartile AS income_quartile,
    COUNT(*) AS n_countries,
    ROUND(AVG(share), 1) AS mean_share_pct,
    CAST(ROUND(MIN(gdppc), 0) AS INTEGER) AS min_gdppc_ppp2021,
    CAST(ROUND(MAX(gdppc), 0) AS INTEGER) AS max_gdppc_ppp2021,
    CAST(ROUND(AVG(gdppc), 0) AS INTEGER) AS mean_gdppc_ppp2021
FROM q
GROUP BY quartile
ORDER BY quartile;


-- Q14 -- Decade means for Germany (matrix) -- manufacturing share,
-- average industrial jobs, GDP per worker.
-- Expected (QUESTIONS.md Q14): manufacturing share 21.0% (1991-99) ->
-- 19.7% (2000s) -> 19.9% (2010s) -> 18.5% (2020-24); average industrial
-- jobs 13.24m -> 11.54m -> 11.26m -> 11.28m; GDP per worker $101,728 ->
-- $114,640 -> $119,758 -> $123,700.
SELECT
    y.Decade AS decade,
    COUNT(*) AS n_years,
    ROUND(AVG(CAST(f.ManufShare_Pct AS REAL)), 1) AS mean_share_pct,
    ROUND(AVG(CAST(f.IndustrialEmployment_m AS REAL)), 2) AS mean_industrial_jobs_m,
    CAST(ROUND(AVG(CAST(f.GDPperWorker_PPP AS REAL)), 0) AS INTEGER) AS mean_gdp_per_worker_ppp
FROM FactCountryYear AS f
JOIN DimYear AS y
    ON y.YearKey = f.YearKey
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
GROUP BY y.Decade
ORDER BY MIN(CAST(f.YearKey AS INTEGER));


-- Q15 -- Bump chart: manufacturing-share rank at 1991 / 2000 / 2010 /
-- 2024, ranked among the panel countries with data in that year
-- (1991: 5, 2000: 9, 2010: 10, 2024: 9).
-- Expected (QUESTIONS.md Q15): Germany starts #1 in 1991 (24.6%), is
-- passed by Japan by 2000 (#2), then by China by 2010 (#3), and holds
-- #3 in 2024 (China 24.8%, Japan 18.8%, Germany 18.0%). The UK falls
-- furthest, #4 in 1991 to last (#9) in 2024; France slides #5 -> #8.
-- China enters the chart at #1 in 2010 (its series starts 2004 at 31.5%)
-- and never gives the top spot back.
WITH r AS (
    SELECT
        c.Country AS country,
        CAST(f.YearKey AS INTEGER) AS y,
        RANK() OVER (
            PARTITION BY CAST(f.YearKey AS INTEGER)
            ORDER BY CAST(f.ManufShare_Pct AS REAL) DESC
        ) AS rnk
    FROM FactCountryYear AS f
    JOIN DimCountry AS c
        ON c.CountryKey = f.CountryKey
    WHERE CAST(f.YearKey AS INTEGER) IN (1991, 2000, 2010, 2024)
      AND f.ManufShare_Pct <> ''
)
SELECT
    country,
    MAX(CASE WHEN y = 1991 THEN rnk END) AS rank_1991,
    MAX(CASE WHEN y = 2000 THEN rnk END) AS rank_2000,
    MAX(CASE WHEN y = 2010 THEN rnk END) AS rank_2010,
    MAX(CASE WHEN y = 2024 THEN rnk END) AS rank_2024
FROM r
GROUP BY country
ORDER BY rank_2024 NULLS LAST;


-- Q19 -- Europe 2023, top 10: manufacturing share among the 43 tile-map
-- countries (ISO codes below), ranked highest first.
-- The 43 tile-map ISOs: ISL FRO NOR SWE FIN EST RUS IRL GBR DNK LVA BLR
-- NLD DEU POL LTU UKR PRT ESP FRA BEL LUX CZE SVK MDA AND CHE SVN AUT
-- HUN ROU ITA HRV BIH SRB SMR MNE XKX MKD TUR ALB GRC CYP. All 43 are
-- present in the 183-country cross-section.
-- Expected (QUESTIONS.md Q19): San Marino 31.8% and Ireland 29.8% top
-- the map; Germany ranks #8 of the 43 (18.9%), inside the
-- Central-European high-share belt (Czechia 20.4%, Slovenia 19.5%,
-- Switzerland 19.4%, Germany 18.9%, Poland 17.5%, Hungary 17.2%,
-- Slovakia 16.9%).
SELECT
    RANK() OVER (ORDER BY CAST(f.ManufShare_Pct AS REAL) DESC) AS rank,
    c.Country AS country,
    c.ISO_Code AS iso,
    ROUND(CAST(f.ManufShare_Pct AS REAL), 1) AS manuf_share_pct_2023
FROM FactCountryYear_Full AS f
JOIN DimCountry_Full AS c
    ON c.CountryKey = f.CountryKey
WHERE CAST(f.YearKey AS INTEGER) = 2023
  AND c.ISO_Code IN (
      'ISL', 'FRO', 'NOR', 'SWE', 'FIN', 'EST', 'RUS', 'IRL', 'GBR',
      'DNK', 'LVA', 'BLR', 'NLD', 'DEU', 'POL', 'LTU', 'UKR', 'PRT',
      'ESP', 'FRA', 'BEL', 'LUX', 'CZE', 'SVK', 'MDA', 'AND', 'CHE',
      'SVN', 'AUT', 'HUN', 'ROU', 'ITA', 'HRV', 'BIH', 'SRB', 'SMR',
      'MNE', 'XKX', 'MKD', 'TUR', 'ALB', 'GRC', 'CYP'
  )
ORDER BY rank
LIMIT 10;
