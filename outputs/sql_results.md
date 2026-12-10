# SQL query results

Produced by `src/build_db.py` running `sql/queries.sql` against `industry.db`.

## Q1. Germany: manufacturing share of GDP, 1991–2024 (yearly series)

```sql
SELECT year, ROUND(manuf_share_gdp, 2) AS manuf_share_gdp_pct
FROM panel WHERE iso_code = 'DEU' ORDER BY year;
```

|   year |   manuf_share_gdp_pct |
|-------:|----------------------:|
|   1991 |                 24.62 |
|   1992 |                 23.17 |
|   1993 |                 21.05 |
|   1994 |                 20.5  |
|   1995 |                 20.22 |
|   1996 |                 19.73 |
|   1997 |                 19.89 |
|   1998 |                 20.09 |
|   1999 |                 19.74 |
|   2000 |                 20.28 |
|   2001 |                 20.09 |
|   2002 |                 19.48 |
|   2003 |                 19.55 |
|   2004 |                 19.79 |
|   2005 |                 19.77 |
|   2006 |                 20.34 |
|   2007 |                 20.53 |
|   2008 |                 19.76 |
|   2009 |                 17.34 |
|   2010 |                 19.43 |
|   2011 |                 20.12 |
|   2012 |                 20.05 |
|   2013 |                 19.76 |
|   2014 |                 20.11 |
|   2015 |                 20.14 |
|   2016 |                 20.41 |
|   2017 |                 20.09 |
|   2018 |                 19.81 |
|   2019 |                 19.31 |
|   2020 |                 18.53 |
|   2021 |                 18.57 |
|   2022 |                 18.32 |
|   2023 |                 18.94 |
|   2024 |                 18.01 |

## Q2. Germany: manufacturing value added in constant 2015 US$ by decade

```sql
SELECT
  CASE WHEN year BETWEEN 1991 AND 1999 THEN '1990s'
       WHEN year BETWEEN 2000 AND 2009 THEN '2000s'
       WHEN year BETWEEN 2010 AND 2019 THEN '2010s'
       ELSE '2020s' END AS decade,
  ROUND(AVG(manuf_va_const_usd) / 1e9, 1) AS mean_manuf_va_bn_usd,
  ROUND(MAX(manuf_va_const_usd) / 1e9, 1) AS max_manuf_va_bn_usd,
  COUNT(*) AS years
FROM panel WHERE iso_code = 'DEU' GROUP BY decade ORDER BY decade;
```

| decade   |   mean_manuf_va_bn_usd |   max_manuf_va_bn_usd |   years |
|:---------|-----------------------:|----------------------:|--------:|
| 1990s    |                  496.3 |                 531.7 |       9 |
| 2000s    |                  568   |                 644.7 |      10 |
| 2010s    |                  687.8 |                 749.6 |      10 |
| 2020s    |                  725.2 |                 754.6 |       5 |

## Q3. Germany: the five largest single-year falls in manufacturing value added

```sql
SELECT year, pct_change FROM (
  SELECT year,
    ROUND((manuf_va_const_usd - LAG(manuf_va_const_usd) OVER (ORDER BY year))
          / LAG(manuf_va_const_usd) OVER (ORDER BY year) * 100, 1) AS pct_change
  FROM panel WHERE iso_code = 'DEU')
WHERE pct_change IS NOT NULL
ORDER BY pct_change ASC LIMIT 5;
```

|   year |   pct_change |
|-------:|-------------:|
|   2009 |        -19.9 |
|   2020 |         -8.3 |
|   1993 |         -8.1 |
|   2024 |         -4.3 |
|   2002 |         -2.9 |

## Q4. Cross-country comparison, 2024: manufacturing share, industry share,

```sql
SELECT country,
  ROUND(manuf_share_gdp, 2) AS manuf_share_gdp_pct,
  ROUND(industry_share_gdp, 2) AS industry_share_gdp_pct,
  ROUND(emp_industry_share, 2) AS emp_industry_pct,
  ROUND(gdp_per_person_employed_ppp, 0) AS gdp_per_worker_ppp_usd
FROM panel WHERE year = 2024 AND iso_code IN
  ('DEU', 'FRA', 'ITA', 'POL', 'GBR', 'JPN', 'EUU')
ORDER BY manuf_share_gdp DESC;
```

| country        |   manuf_share_gdp_pct |   industry_share_gdp_pct |   emp_industry_pct |   gdp_per_worker_ppp_usd |
|:---------------|----------------------:|-------------------------:|-------------------:|-------------------------:|
| Japan          |                 18.82 |                    26.78 |              23.34 |                    86866 |
| Germany        |                 18.01 |                    25.62 |              26.29 |                   123669 |
| Poland         |                 16.08 |                    27.25 |              30.2  |                    92968 |
| Italy          |                 15.08 |                    22.72 |              26.68 |                   130437 |
| European Union |                 14.34 |                    22.32 |              24.18 |                   117217 |
| France         |                  9.57 |                    17.21 |              19.54 |                   127332 |
| United Kingdom |                  7.97 |                    17.09 |              16.12 |                   109554 |

## Q5. Germany: employment structure, 1991 vs 2024

```sql
SELECT year,
  ROUND(emp_industry_share, 2) AS industry_pct,
  ROUND(emp_services_share, 2) AS services_pct,
  ROUND(emp_agri_share, 2) AS agriculture_pct
FROM panel WHERE iso_code = 'DEU' AND year IN (1991, 2024) ORDER BY year;
```

|   year |   industry_pct |   services_pct |   agriculture_pct |
|-------:|---------------:|---------------:|------------------:|
|   1991 |          38.43 |          57.92 |              3.64 |
|   2024 |          26.29 |          72.62 |              1.09 |

## Q6. Germany: labour productivity (GDP per person employed, PPP) by decade

```sql
SELECT
  CASE WHEN year BETWEEN 1991 AND 1999 THEN '1990s'
       WHEN year BETWEEN 2000 AND 2009 THEN '2000s'
       WHEN year BETWEEN 2010 AND 2019 THEN '2010s'
       ELSE '2020s' END AS decade,
  ROUND(AVG(gdp_per_person_employed_ppp), 0) AS mean_gdp_per_worker_ppp_usd,
  ROUND((MAX(gdp_per_person_employed_ppp) / MIN(gdp_per_person_employed_ppp) - 1) * 100, 1)
    AS within_decade_change_pct
FROM panel WHERE iso_code = 'DEU' GROUP BY decade ORDER BY decade;
```

| decade   |   mean_gdp_per_worker_ppp_usd |   within_decade_change_pct |
|:---------|------------------------------:|---------------------------:|
| 1990s    |                        101728 |                       16.1 |
| 2000s    |                        114640 |                        6.8 |
| 2010s    |                        119758 |                        6.7 |
| 2020s    |                        123700 |                        4.5 |

## Q7. Germany: manufacturing value added per industrial worker, 1991 vs 2024

```sql
SELECT year,
  ROUND(manuf_va_const_usd /
    (labour_force * (1 - unemployment_rate / 100.0) * emp_industry_share / 100.0), 0)
    AS manuf_va_per_industrial_worker_usd
FROM panel WHERE iso_code = 'DEU' AND year IN (1991, 2000, 2010, 2020, 2024)
ORDER BY year;
```

|   year |   manuf_va_per_industrial_worker_usd |
|-------:|-------------------------------------:|
|   1991 |                                36589 |
|   2000 |                                43436 |
|   2010 |                                54035 |
|   2020 |                                59725 |
|   2024 |                                63900 |

## Q8. Cross-country regression panel, 2023: manufacturing share by income

```sql
SELECT income_quartile,
  COUNT(*) AS countries,
  ROUND(AVG(value_manuf), 2) AS mean_manuf_share_pct,
  ROUND(MIN(value_manuf), 2) AS min_manuf_share_pct,
  ROUND(MAX(value_manuf), 2) AS max_manuf_share_pct
FROM (SELECT NTILE(4) OVER (ORDER BY value_gdp) AS income_quartile,
             value_manuf FROM cross2023)
GROUP BY income_quartile ORDER BY income_quartile;
```

|   income_quartile |   countries |   mean_manuf_share_pct |   min_manuf_share_pct |   max_manuf_share_pct |
|------------------:|------------:|-----------------------:|----------------------:|----------------------:|
|                 1 |          46 |                  10.04 |                  0.51 |                 26.33 |
|                 2 |          46 |                  11.95 |                  1.14 |                 29.19 |
|                 3 |          46 |                  11.55 |                  0.47 |                 25.48 |
|                 4 |          45 |                  12.34 |                  0.33 |                 43.69 |

## Q9. High-technology exports (% of manufactured exports), 2007 vs 2024

```sql
SELECT country,
  ROUND(MAX(CASE WHEN year = 2007 THEN hightech_exports_share END), 2) AS ht_2007_pct,
  ROUND(MAX(CASE WHEN year = 2024 THEN hightech_exports_share END), 2) AS ht_2024_pct,
  ROUND(MAX(CASE WHEN year = 2024 THEN hightech_exports_share END)
      - MAX(CASE WHEN year = 2007 THEN hightech_exports_share END), 2) AS change_pp
FROM panel WHERE iso_code IN
  ('DEU', 'FRA', 'ITA', 'POL', 'GBR', 'USA', 'CHN', 'JPN', 'EUU')
GROUP BY country ORDER BY ht_2024_pct DESC;
```

| country        |   ht_2007_pct |   ht_2024_pct |   change_pp |
|:---------------|--------------:|--------------:|------------:|
| United Kingdom |         20.88 |         29.23 |        8.35 |
| China          |         30.24 |         26.28 |       -3.96 |
| United States  |         29.9  |         24.32 |       -5.58 |
| France         |         20.14 |         23.14 |        2.99 |
| European Union |         15.6  |         20.56 |        4.95 |
| Germany        |         15.46 |         17.98 |        2.51 |
| Japan          |         20.07 |         17.55 |       -2.51 |
| Poland         |          3.88 |         13.51 |        9.63 |
| Italy          |          6.73 |         11.89 |        5.16 |
