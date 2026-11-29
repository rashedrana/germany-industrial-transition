# SQL results — Germany Industrial Transition dashboard

Every query in `queries.sql`, run against the star-schema CSVs in
`powerbi/data/` with the repository venv Python (`sqlite3` module,
in-memory database, CSVs loaded as TEXT exactly as `sqlite3 .import`
loads them). Each query is followed by its real result table.
Expected values are from `QUESTIONS.md` and `outputs/results.json`;
verification notes sit under each table.

## 1. Q1 — Germany manufacturing share and output, 1991-2024

```sql
SELECT
    CAST(f.YearKey AS INTEGER) AS year,
    ROUND(CAST(f.ManufShare_Pct AS REAL), 1) AS manuf_share_pct,
    ROUND(CAST(f.ManufVA_bnUSD AS REAL), 1) AS manuf_output_bn_usd
FROM FactCountryYear AS f
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
ORDER BY CAST(f.YearKey AS INTEGER);
```

| year | manuf_share_pct | manuf_output_bn_usd |
| --- | --- | --- |
| 1991 | 24.6 | 531.7 |
| 1992 | 23.2 | 517 |
| 1993 | 21.1 | 475.2 |
| 1994 | 20.5 | 488.7 |
| 1995 | 20.2 | 486.5 |
| 1996 | 19.7 | 473.4 |
| 1997 | 19.9 | 492.4 |
| 1998 | 20.1 | 498.1 |
| 1999 | 19.7 | 503.7 |
| 2000 | 20.3 | 539.3 |
| 2001 | 20.1 | 547.2 |
| 2002 | 19.5 | 531.5 |
| 2003 | 19.6 | 537.5 |
| 2004 | 19.8 | 558.5 |
| 2005 | 19.8 | 567.6 |
| 2006 | 20.3 | 616.8 |
| 2007 | 20.5 | 644.7 |
| 2008 | 19.8 | 631.4 |
| 2009 | 17.3 | 505.7 |
| 2010 | 19.4 | 604.6 |
| 2011 | 20.1 | 659.2 |
| 2012 | 20.1 | 647.7 |
| 2013 | 19.8 | 647.4 |
| 2014 | 20.1 | 683.4 |
| 2015 | 20.1 | 689.8 |
| 2016 | 20.4 | 716.6 |
| 2017 | 20.1 | 740.3 |
| 2018 | 19.8 | 749.6 |
| 2019 | 19.3 | 739.1 |
| 2020 | 18.5 | 678 |
| 2021 | 18.6 | 739.9 |
| 2022 | 18.3 | 754.6 |
| 2023 | 18.9 | 742.6 |
| 2024 | 18 | 710.8 |

Rows returned: 34

Verified: matches QUESTIONS.md Q1 and Q3 exactly -- share 24.6% in 1991 -> 18.0% in 2024, output $531.7bn -> $710.8bn, and the share troughed at 17.3% in the 2009 crisis year.

## 2. Q3 — Germany manufacturing output by decade (decade means)

```sql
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
```

| decade | n_years | mean_share_pct | mean_output_bn_usd |
| --- | --- | --- | --- |
| 1990s | 9 | 21 | 496.3 |
| 2000s | 10 | 19.7 | 568 |
| 2010s | 10 | 19.9 | 687.8 |
| 2020s | 5 | 18.5 | 725.2 |

Rows returned: 4

Verified: the decade mean shares match QUESTIONS.md Q14 exactly (21.0% / 19.7% / 19.9% / 18.5%). The output means are computed from the same rows -- they rise every decade (496.3 -> 568.0 -> 687.8 -> 725.2 $bn) even as the share falls, which is the Q3 story: share down, output up.

## 3. Q3 — Peak manufacturing output year for Germany

```sql
SELECT
    CAST(f.YearKey AS INTEGER) AS year,
    ROUND(CAST(f.ManufVA_bnUSD AS REAL), 1) AS manuf_output_bn_usd
FROM FactCountryYear AS f
WHERE f.CountryKey = 1
  AND f.ManufShare_Pct <> ''
ORDER BY CAST(f.ManufVA_bnUSD AS REAL) DESC
LIMIT 1;
```

| year | manuf_output_bn_usd |
| --- | --- |
| 2022 | 754.6 |

Rows returned: 1

Verified: matches QUESTIONS.md Q3 -- peak $754.6bn in 2022, slipping to $710.8bn in 2024 (-5.8%).

## 4. Q6 — Waterfall sub-period deltas in manufacturing value added, Germany

```sql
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
```

| delta_1991_2000 | delta_2000_2008 | delta_2008_2009 | delta_2009_2018 | delta_2018_2022 | delta_2022_2024 | net_1991_2024 |
| --- | --- | --- | --- | --- | --- | --- |
| 7.6 | 92.1 | -125.8 | 244 | 5 | -43.8 | 179.1 |

Rows returned: 1

Verified: matches QUESTIONS.md Q6 exactly -- 1991-2000 +7.6, 2000-2008 +92.1, 2008-2009 -125.8, 2009-2018 +244.0, 2018-2022 +5.0, 2022-2024 -43.8, net 1991->2024 +179.1. The deltas come from the long table's full-precision dollar values (FactIndicator, IndicatorKey 3); see the note in queries.sql for why the wide table's 2-decimal $bn values would give 92.2 and 243.9 on two sub-periods.

## 5. Q7 — Manufacturing-share ranking, 2024

```sql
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
```

| rank | country | manuf_share_pct_2024 |
| --- | --- | --- |
| 1 | China | 24.8 |
| 2 | Japan | 18.8 |
| 3 | Germany | 18 |
| 4 | Poland | 16.1 |
| 5 | Italy | 15.1 |
| 6 | World | 14.9 |
| 7 | European Union | 14.3 |
| 8 | France | 9.6 |
| 9 | United Kingdom | 8 |

Rows returned: 9

Verified: matches QUESTIONS.md Q7 exactly -- #3 of the 9 panel countries with 2024 data (China 24.8%, Japan 18.8%, Germany 18.0%, Poland 16.1%, Italy 15.1%, World 14.9%, EU 14.3%, France 9.6%, UK 8.0%). The US is excluded: its 2024 manufacturing-share value is missing in this WDI vintage.

## 6. Q8 / Q17 — Manufacturing-share change, first available year -> latest available year

```sql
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
```

| country | first_year | first_share_pct | latest_year | latest_share_pct | change_pp |
| --- | --- | --- | --- | --- | --- |
| United Kingdom | 1991 | 16.2 | 2024 | 8 | -8.2 |
| China | 2004 | 31.5 | 2024 | 24.8 | -6.7 |
| Germany | 1991 | 24.6 | 2024 | 18 | -6.6 |
| France | 1991 | 15.7 | 2024 | 9.6 | -6.2 |
| United States | 1997 | 16.1 | 2021 | 10.5 | -5.6 |
| European Union | 1991 | 19.7 | 2024 | 14.3 | -5.4 |
| Japan | 1994 | 23.4 | 2024 | 18.8 | -4.6 |
| World | 1997 | 19.2 | 2024 | 14.9 | -4.3 |
| Italy | 1991 | 19.3 | 2024 | 15.1 | -4.2 |
| Poland | 1995 | 19.3 | 2024 | 16.1 | -3.2 |

Rows returned: 10

Verified: matches QUESTIONS.md Q8 and Q17 exactly -- UK -8.2 pp (16.2% -> 8.0%, 1991-2024) fell most, then China -6.7 pp (31.5% -> 24.8%, 2004-2024) and Germany -6.6 pp (24.6% -> 18.0%); Poland lost least at -3.2 pp (19.3% -> 16.1%, 1995-2024). All ten panel countries lost share. The US row uses its latest available year, 2021 (-5.6 pp since 1997), as in Q17.

## 7. Q11 — Cross-section size: countries in the 2023 scatter

```sql
SELECT
    COUNT(*) AS countries_in_2023_cross_section
FROM FactCountryYear_Full
WHERE CAST(YearKey AS INTEGER) = 2023;
```

| countries_in_2023_cross_section |
| --- |
| 183 |

Rows returned: 1

Verified: matches QUESTIONS.md Q11 and results.json (cross_n) -- 183 countries in the 2023 cross-section.

## 8. Q11 — Cross-section 2023 by income quartile

```sql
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
```

| income_quartile | n_countries | mean_share_pct | min_gdppc_ppp2021 | max_gdppc_ppp2021 | mean_gdppc_ppp2021 |
| --- | --- | --- | --- | --- | --- |
| 1 | 46 | 10 | 1033 | 6695 | 3754 |
| 2 | 46 | 11.9 | 6775 | 18407 | 12474 |
| 3 | 46 | 11.6 | 18701 | 41768 | 28884 |
| 4 | 45 | 12.3 | 42783 | 130297 | 67502 |

Rows returned: 4

Verified: the four quartile counts sum to 183, the cross-section size above. The mean shares are nearly flat across income quartiles (10.0% / 11.9% / 11.6% / 12.3%), matching QUESTIONS.md Q11: income explains almost none of the variation (paper regression R-squared 0.008). The regression itself is share on the natural log of GDP per capita (slope 0.547, intercept 6.16) and needs a logarithm, which is not standard SQL, so it is not computed in queries.sql; it was checked in Python instead -- Germany: predicted 12.21% at $63,140 per capita, actual 18.94%, residual +6.73 pp, exactly as in results.json.

## 9. Q14 — Decade means for Germany

```sql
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
```

| decade | n_years | mean_share_pct | mean_industrial_jobs_m | mean_gdp_per_worker_ppp |
| --- | --- | --- | --- | --- |
| 1990s | 9 | 21 | 13.24 | 101728 |
| 2000s | 10 | 19.7 | 11.54 | 114640 |
| 2010s | 10 | 19.9 | 11.26 | 119758 |
| 2020s | 5 | 18.5 | 11.28 | 123700 |

Rows returned: 4

Verified: matches QUESTIONS.md Q14 exactly -- share 21.0% / 19.7% / 19.9% / 18.5%, industrial jobs 13.24m / 11.54m / 11.26m / 11.28m, GDP per worker $101,728 / $114,640 / $119,758 / $123,700.

## 10. Q15 — Bump chart: manufacturing-share rank at 1991 / 2000 / 2010 / 2024

```sql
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
```

| country | rank_1991 | rank_2000 | rank_2010 | rank_2024 |
| --- | --- | --- | --- | --- |
| China |  |  | 1 | 1 |
| Japan |  | 1 | 2 | 2 |
| Germany | 1 | 2 | 3 | 3 |
| Poland |  | 6 | 4 | 4 |
| Italy | 3 | 4 | 7 | 5 |
| World |  | 3 | 5 | 6 |
| European Union | 2 | 5 | 6 | 7 |
| France | 5 | 8 | 9 | 8 |
| United Kingdom | 4 | 9 | 10 | 9 |
| United States |  | 7 | 8 |  |

Rows returned: 10

Verified: matches QUESTIONS.md Q15 exactly -- Germany #1 in 1991, #2 in 2000, #3 in 2010 and #3 in 2024. The UK falls furthest (#4 -> #9), France slides #5 -> #8, China enters at #1 in 2010 and Japan is #1 in 2000. The counts of countries with data in each benchmark year are 5 (1991), 9 (2000), 10 (2010) and 9 (2024), as stated in Q15; the United States has no rank in 1991 (series starts 1997) or 2024 (no 2024 value).

## 11. Q19 — Europe 2023, top 10 among the 43 tile-map countries

```sql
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
```

| rank | country | iso | manuf_share_pct_2023 |
| --- | --- | --- | --- |
| 1 | San Marino | SMR | 31.8 |
| 2 | Ireland | IRL | 29.8 |
| 3 | Belarus | BLR | 22.2 |
| 4 | Czechia | CZE | 20.4 |
| 5 | Slovenia | SVN | 19.5 |
| 6 | Turkiye | TUR | 19.5 |
| 7 | Switzerland | CHE | 19.4 |
| 8 | Germany | DEU | 18.9 |
| 9 | Poland | POL | 17.5 |
| 10 | Hungary | HUN | 17.2 |

Rows returned: 10

Verified: matches QUESTIONS.md Q19 exactly -- San Marino 31.8% and Ireland 29.8% top the map, Germany ranks #8 of the 43 tile-map countries at 18.9%, inside the Central-European belt (Czechia 20.4%, Slovenia 19.5%, Switzerland 19.4%, Germany 18.9%, Poland 17.5%, Hungary 17.2%, Slovakia 16.9%). All 43 tile-map ISOs are present in the 183-country cross-section (checked separately).
