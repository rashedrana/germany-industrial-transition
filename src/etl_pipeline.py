"""ETL pipeline — Germany's industrial transition (Industry project).

Formalises the extract → transform → load flow that was previously spread
across ``src/download_data.py``, ``src/analysis.py`` and the one-off build
of the Power BI star-schema CSVs (which had no saved builder — this script
is that builder, written from the committed files' verified structure).

Pipeline
--------
extract   read the thirteen World Bank WDI panel downloads, the two
          2023 cross-country downloads and the World Bank country list
          (local copies in ``data/``; download with
          ``src/download_data.py`` if missing — the live World Bank API
          download stays there, this script needs no network).
transform build the paper extract (``data/analysis_subset.csv``) and the
          Power BI star schema (``dashboard/powerbi/data/``):
          DimCountry / DimCountry_Full / DimYear / DimIndicator /
          FactCountryYear / FactIndicator / FactCountryYear_Full /
          FactIndicator_Full.
load      write the CSVs; optionally rebuild the SQLite database
          (``industry.db``) via ``src/build_db.py``.

Transform rules (verified against the committed files, 2026-11-29):
a country-year enters FactCountryYear for every one of the 10 x 34 panel
cells (340 rows); WDI gaps stay as missing values, never filled — that is
why ManufVA_bnUSD is empty in 106 rows (the US, China and the world have
constant-price manufacturing VA for 2015 only in this WDI vintage) and
HighTechExports_Pct is empty before 2007 (160 rows). FactIndicator keeps
one row per country x year x indicator only where the value exists
(4,870 rows); the three derived indicators (keys 14-16) are computed
exactly as in the paper. FactCountryYear_Full is the 183-country 2023
regression sample (real countries only, GDP per capita PPP > 0).
FactIndicator_Full is the panel long table remapped onto the 261-country
dimension plus the 2023 cross-country rows — including 9 duplicated
(country, 2023, indicator 1) rows, where the panel and cross-country
pulls return the same value for the same country (see PIPELINE.md).
Country keys in DimCountry follow the panel order (DEU 1 ... WLD 10);
keys in DimCountry_Full are alphabetical by ISO code (ABW 1 ... ZWE 261).

Rounding: FactCountryYear stores shares and value added in $bn to 2 dp,
industrial employment / labour force / population in millions to 3 dp,
and GDP per worker / GDP per capita to 0 dp. FactIndicator and
FactIndicator_Full store Value to 4 dp, using Python's builtin round()
— pandas .round() is NOT used there because its scale-multiply rounding
moves two industry-VA values by 1 float64 ULP (China 2012, World 2010).
FactCountryYear_Full stores the manufacturing share to 2 dp and GDP per
capita PPP to 0 dp.

Usage:
    python src/etl_pipeline.py [--validate-only] [--out-dir DIR]
``--validate-only`` rebuilds everything in memory and compares it with
the committed CSVs without writing anything. ``--out-dir DIR`` writes
the rebuilt files under DIR (``DIR/data/`` and
``DIR/dashboard/powerbi/data/``) instead of the repo, for a rebuild test.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
PB = REPO / "dashboard" / "powerbi" / "data"

PANEL = ["DEU", "FRA", "ITA", "POL", "GBR", "USA", "CHN", "JPN", "EUU", "WLD"]
YEARS = list(range(1991, 2025))

# short name -> raw download file (same order as src/analysis.py FILES).
FILES = {
    "manuf_share_gdp": "wb_manuf_share_gdp.csv",
    "industry_share_gdp": "wb_industry_share_gdp.csv",
    "manuf_va_const_usd": "wb_manuf_va_const_usd.csv",
    "industry_va_const_usd": "wb_industry_va_const_usd.csv",
    "emp_industry_share": "wb_emp_industry_share.csv",
    "emp_services_share": "wb_emp_services_share.csv",
    "emp_agri_share": "wb_emp_agri_share.csv",
    "labour_force": "wb_labour_force.csv",
    "unemployment_rate": "wb_unemployment_rate.csv",
    "gdp_per_capita_const_usd": "wb_gdp_per_capita_const_usd.csv",
    "gdp_per_person_employed_ppp": "wb_gdp_per_person_employed_ppp.csv",
    "hightech_exports_share": "wb_hightech_exports_share.csv",
    "population": "wb_population.csv",
}

# IndicatorKey, short name in the panel (None = derived / cross-only),
# WDI code, display name, category, unit — exactly DimIndicator.csv.
INDICATORS = [
    (1, "manuf_share_gdp", "NV.IND.MANF.ZS",
     "Manufacturing value added (% of GDP)", "Structure", "% of GDP"),
    (2, "industry_share_gdp", "NV.IND.TOTL.ZS",
     "Industry value added (% of GDP)", "Structure", "% of GDP"),
    (3, "manuf_va_const_usd", "NV.IND.MANF.KD",
     "Manufacturing value added (constant 2015 US$)", "Output",
     "constant 2015 US$"),
    (4, "industry_va_const_usd", "NV.IND.TOTL.KD",
     "Industry value added (constant 2015 US$)", "Output",
     "constant 2015 US$"),
    (5, "emp_industry_share", "SL.IND.EMPL.ZS",
     "Employment in industry (% of total)", "Employment",
     "% of employment"),
    (6, "emp_services_share", "SL.SRV.EMPL.ZS",
     "Employment in services (% of total)", "Employment",
     "% of employment"),
    (7, "emp_agri_share", "SL.AGR.EMPL.ZS",
     "Employment in agriculture (% of total)", "Employment",
     "% of employment"),
    (8, "labour_force", "SL.TLF.TOTL.IN",
     "Labour force, total", "Employment", "persons"),
    (9, "unemployment_rate", "SL.UEM.TOTL.ZS",
     "Unemployment rate (% of labour force)", "Employment", "%"),
    (10, "gdp_per_capita_const_usd", "NY.GDP.PCAP.KD",
     "GDP per capita (constant 2015 US$)", "Income & productivity",
     "constant 2015 US$"),
    (11, "gdp_per_person_employed_ppp", "SL.GDP.PCAP.EM.KD",
     "GDP per person employed (constant 2017 PPP $)",
     "Income & productivity", "constant 2017 PPP $"),
    (12, "hightech_exports_share", "TX.VAL.TECH.MF.ZS",
     "High-tech exports (% of manufactured exports)",
     "Trade & technology", "% of manufactured exports"),
    (13, "population", "SP.POP.TOTL",
     "Population, total", "Context", "persons"),
    (14, None, "derived",
     "Industrial employment (derived)", "Employment",
     "millions of persons"),
    (15, None, "derived",
     "Manufacturing VA per industrial worker (derived)",
     "Income & productivity", "constant 2015 US$"),
    (16, None, "derived",
     "Manufacturing VA per capita (derived)", "Income & productivity",
     "constant 2015 US$"),
    (17, None, "NY.GDP.PCAP.PP.KD",
     "GDP per capita, PPP (constant 2021 intl $)",
     "Income & productivity", "constant 2021 intl $"),
]

# Expected row counts (model_diagram.md) and spot values (results.json /
# QUESTIONS.md) checked by validate().
EXPECTED_ROWS = {
    "analysis_subset": 340, "DimCountry": 10, "DimCountry_Full": 261,
    "DimYear": 34, "DimIndicator": 17, "FactCountryYear": 340,
    "FactIndicator": 4870, "FactCountryYear_Full": 183,
    "FactIndicator_Full": 5339,
}


def round4(series):
    """Round to 4 dp with Python's builtin round(), NaN-safe.

    pandas .round() multiplies by 10**4, rounds and divides again; above
    ~1e12 that loses the value by 1 float64 ULP (verified: China 2012 and
    World 2010 industry value added). Python's round() is correctly
    rounded and reproduces the committed values exactly.
    """
    return series.map(lambda v: round(v, 4) if pd.notna(v) else v)


# ---------------------------------------------------------------- extract
def extract():
    """Read the WDI downloads + country list; return a dict of frames."""
    needed = ([DATA / fname for fname in FILES.values()]
              + [DATA / "wb_cross_manuf_share_2023.csv",
                 DATA / "wb_cross_gdp_pcap_ppp_2023.csv",
                 DATA / "wb_countries.csv"])
    missing = [p for p in needed if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "Missing source file(s): " + ", ".join(str(p) for p in missing)
            + " — run `python src/download_data.py` first.")
    frames = {}
    for short, fname in FILES.items():
        frames[short] = pd.read_csv(DATA / fname)[
            ["country", "iso_code", "year", "value"]].rename(
            columns={"value": short})
    frames["cross_manuf"] = pd.read_csv(
        DATA / "wb_cross_manuf_share_2023.csv")
    frames["cross_gdp"] = pd.read_csv(
        DATA / "wb_cross_gdp_pcap_ppp_2023.csv")
    countries = pd.read_csv(DATA / "wb_countries.csv")
    # The raw country list carries trailing spaces in some country/region
    # strings ("Latin America & Caribbean "); the dimension stores them
    # stripped.
    for col in ("iso_code", "country", "region"):
        countries[col] = countries[col].str.strip()
    frames["countries"] = countries
    return frames


# -------------------------------------------------------------- transform
def build_paper_extract(frames):
    """Wide 10-country x 1991-2024 panel (data/analysis_subset.csv).

    Same merge as src/analysis.py: outer-join the thirteen indicator
    files on country / iso_code / year, keep the panel countries and
    years, sort by ISO code then year.
    """
    panel = frames["manuf_share_gdp"]
    for short in list(FILES)[1:]:
        panel = panel.merge(frames[short],
                            on=["country", "iso_code", "year"], how="outer")
    panel = panel[panel.iso_code.isin(PANEL) & panel.year.isin(YEARS)]
    panel = panel.sort_values(["iso_code", "year"]).reset_index(drop=True)
    return panel[["country", "iso_code", "year"] + list(FILES)]


def build_dimensions(frames):
    """DimCountry, DimCountry_Full, DimYear, DimIndicator."""
    countries = frames["countries"]
    region_of = dict(zip(countries.iso_code, countries.region))
    country_of = dict(zip(countries.iso_code, countries.country))
    panel = frames["manuf_share_gdp"]
    panel_country = {iso: g.country.iloc[0]
                     for iso, g in panel.groupby("iso_code")}
    panel_key = {iso: i + 1 for i, iso in enumerate(PANEL)}
    dim_country = pd.DataFrame([
        {"CountryKey": panel_key[iso], "Country": panel_country[iso],
         "ISO_Code": iso, "Region": region_of[iso]} for iso in PANEL])

    # Full dimension: the 261 ISO-coded entities the 2023 cross-country
    # pull returned (both cross files return the same ISO set); keys are
    # alphabetical by ISO code. The five income-group rows in the cross
    # files have no ISO code and get no key.
    isos_full = sorted(frames["cross_manuf"].iso_code.dropna().unique())
    isos_gdp = sorted(frames["cross_gdp"].iso_code.dropna().unique())
    if isos_full != isos_gdp:
        raise ValueError("cross-country pulls disagree on ISO codes: "
                         f"{len(isos_full)} vs {len(isos_gdp)} entities")
    full_key = {iso: i + 1 for i, iso in enumerate(isos_full)}
    dim_country_full = pd.DataFrame([
        {"CountryKey": full_key[iso], "Country": country_of[iso],
         "ISO_Code": iso, "Region": region_of[iso]} for iso in isos_full])

    dim_year = pd.DataFrame({
        "YearKey": YEARS, "Year": YEARS,
        "Decade": [f"{(y // 10) * 10}s" for y in YEARS]})
    dim_indicator = pd.DataFrame([
        {"IndicatorKey": key, "Indicator": name, "IndicatorCode": code,
         "Category": cat, "Unit": unit}
        for key, _short, code, name, cat, unit in INDICATORS])
    return dim_country, dim_country_full, dim_year, dim_indicator, \
        panel_key, full_key


def build_facts(panel, frames, panel_key, full_key):
    """FactCountryYear, FactIndicator, FactCountryYear_Full,
    FactIndicator_Full."""
    p = panel.copy()
    p["CountryKey"] = p.iso_code.map(panel_key)
    # Derived quantities, exactly as in src/analysis.py:
    # employed persons = labour force x (1 - unemployment) and
    # industrial employment = employed x industry employment share.
    employed = p.labour_force * (1 - p.unemployment_rate / 100)
    ind_emp_persons = employed * p.emp_industry_share / 100

    fcy = pd.DataFrame({
        "CountryKey": p.CountryKey.astype(int),
        "YearKey": p.year.astype(int),
        "ManufShare_Pct": p.manuf_share_gdp.round(2),
        "IndustryShare_Pct": p.industry_share_gdp.round(2),
        "ManufVA_bnUSD": (p.manuf_va_const_usd / 1e9).round(2),
        "IndustryVA_bnUSD": (p.industry_va_const_usd / 1e9).round(2),
        "EmpIndustry_Pct": p.emp_industry_share.round(2),
        "EmpServices_Pct": p.emp_services_share.round(2),
        "EmpAgri_Pct": p.emp_agri_share.round(2),
        "IndustrialEmployment_m": (ind_emp_persons / 1e6).round(3),
        "GDPperWorker_PPP": p.gdp_per_person_employed_ppp.round(0),
        "GDPperCapita_USD": p.gdp_per_capita_const_usd.round(0),
        "HighTechExports_Pct": p.hightech_exports_share.round(2),
        "Unemployment_Pct": p.unemployment_rate.round(2),
        "LabourForce_m": (p.labour_force / 1e6).round(3),
        "Population_m": (p.population / 1e6).round(3),
    }).sort_values(["CountryKey", "YearKey"]).reset_index(drop=True)

    rows = []
    for key, short, _code, _name, _cat, _unit in INDICATORS:
        if short is None:
            continue
        d = p[["CountryKey", "year"]].copy()
        d["IndicatorKey"] = key
        d["Value"] = round4(p[short])
        rows.append(d.rename(columns={"year": "YearKey"}))
    # Derived indicators 14-16 (see PIPELINE.md for the formulas).
    d14 = p[["CountryKey", "year"]].copy()
    d14["IndicatorKey"] = 14
    d14["Value"] = round4(ind_emp_persons / 1e6)
    rows.append(d14.rename(columns={"year": "YearKey"}))
    d15 = p[["CountryKey", "year"]].copy()
    d15["IndicatorKey"] = 15
    # Manufacturing VA per industrial worker uses industry employment as
    # a proxy for manufacturing employment: an approximation, labelled
    # as such in the paper and the data dictionary.
    d15["Value"] = round4(p.manuf_va_const_usd / ind_emp_persons)
    rows.append(d15.rename(columns={"year": "YearKey"}))
    d16 = p[["CountryKey", "year"]].copy()
    d16["IndicatorKey"] = 16
    d16["Value"] = round4(p.manuf_va_const_usd / p.population)
    rows.append(d16.rename(columns={"year": "YearKey"}))
    fi = (pd.concat(rows, ignore_index=True)
          .dropna(subset=["Value"])
          .sort_values(["CountryKey", "YearKey", "IndicatorKey"])
          .reset_index(drop=True))
    fi = fi[["CountryKey", "YearKey", "IndicatorKey", "Value"]]

    # 2023 cross-section: the paper's regression sample, exactly as in
    # src/analysis.py Finding 8 — both indicators present, real
    # countries only (World Bank region != "Aggregates"), GDP per capita
    # PPP > 0. That filter turns the 228 / 241 raw cross rows into 183.
    countries = frames["countries"]
    region_of = dict(zip(countries.iso_code, countries.region))
    cross = (frames["cross_manuf"][["iso_code", "value"]]
             .rename(columns={"value": "value_manuf"})
             .merge(frames["cross_gdp"][["iso_code", "value"]]
                    .rename(columns={"value": "value_gdp"}),
                    on="iso_code"))
    cross = cross.dropna()
    cross = cross[(cross.iso_code.map(region_of) != "Aggregates")
                  & (cross.value_gdp > 0)]
    fcyf = pd.DataFrame({
        "CountryKey": cross.iso_code.map(full_key).astype(int),
        "YearKey": 2023,
        "ManufShare_Pct": cross.value_manuf.round(2),
        "GDPperCapita_PPP2021": cross.value_gdp.round(0),
    }).sort_values("CountryKey").reset_index(drop=True)

    # Full long table: the panel long table remapped onto the 261-country
    # dimension, plus the 2023 cross-country rows (indicator 1 from the
    # manufacturing-share pull, indicator 17 from the GDP-per-capita
    # pull). No de-duplication: the 9 panel countries with 2023
    # manufacturing-share data appear twice for (country, 2023,
    # indicator 1) — once from the panel, once from the cross pull —
    # with identical values. That is a quirk of the original build,
    # preserved here so the file reproduces exactly (see PIPELINE.md).
    remap = {panel_key[iso]: full_key[iso] for iso in PANEL}
    fif_panel = fi.copy()
    fif_panel["CountryKey"] = fif_panel.CountryKey.map(remap)
    cross_rows = []
    for key, frame in ((1, frames["cross_manuf"]),
                       (17, frames["cross_gdp"])):
        d = frame.dropna(subset=["iso_code", "value"]).copy()
        d["CountryKey"] = d.iso_code.map(full_key)
        d["YearKey"] = 2023
        d["IndicatorKey"] = key
        d["Value"] = round4(d["value"])
        cross_rows.append(d[["CountryKey", "YearKey", "IndicatorKey",
                            "Value"]])
    fif = (pd.concat([fif_panel] + cross_rows, ignore_index=True)
           .sort_values(["CountryKey", "YearKey", "IndicatorKey"])
           .reset_index(drop=True))
    return fcy, fi, fcyf, fif


def transform(frames):
    """Run the full transform; return a dict of table name -> DataFrame."""
    panel = build_paper_extract(frames)
    dc, dcf, dy, di, panel_key, full_key = build_dimensions(frames)
    fcy, fi, fcyf, fif = build_facts(panel, frames, panel_key, full_key)
    return {
        "analysis_subset": panel,
        "DimCountry": dc, "DimCountry_Full": dcf, "DimYear": dy,
        "DimIndicator": di, "FactCountryYear": fcy, "FactIndicator": fi,
        "FactCountryYear_Full": fcyf, "FactIndicator_Full": fif,
    }


# ------------------------------------------------------------------ load
def load(tables, out_pb=PB, out_data=DATA):
    """Write the rebuilt tables to their committed locations."""
    out_data.mkdir(parents=True, exist_ok=True)
    out_pb.mkdir(parents=True, exist_ok=True)
    tables["analysis_subset"].to_csv(
        out_data / "analysis_subset.csv", index=False)
    for name in ("DimCountry", "DimCountry_Full", "DimYear",
                 "DimIndicator", "FactCountryYear", "FactIndicator",
                 "FactCountryYear_Full", "FactIndicator_Full"):
        tables[name].to_csv(out_pb / f"{name}.csv", index=False)
    return len(tables)


# ------------------------------------------------------------- validate
def validate(tables):
    """Compare rebuilt tables against the committed CSVs; print a report.

    Returns the number of failing checks (0 = exact reproduction).
    """
    committed = {
        "analysis_subset": DATA / "analysis_subset.csv",
        "DimCountry": PB / "DimCountry.csv",
        "DimCountry_Full": PB / "DimCountry_Full.csv",
        "DimYear": PB / "DimYear.csv",
        "DimIndicator": PB / "DimIndicator.csv",
        "FactCountryYear": PB / "FactCountryYear.csv",
        "FactIndicator": PB / "FactIndicator.csv",
        "FactCountryYear_Full": PB / "FactCountryYear_Full.csv",
        "FactIndicator_Full": PB / "FactIndicator_Full.csv",
    }
    # Row order in the committed files is canonical (sorted by natural
    # key), so compare after sorting both sides the same way.
    sort_keys = {
        "analysis_subset": ["iso_code", "year"],
        "DimCountry": ["CountryKey"], "DimCountry_Full": ["CountryKey"],
        "DimYear": ["YearKey"], "DimIndicator": ["IndicatorKey"],
        "FactCountryYear": ["CountryKey", "YearKey"],
        "FactIndicator": ["CountryKey", "YearKey", "IndicatorKey"],
        "FactCountryYear_Full": ["CountryKey"],
        "FactIndicator_Full": ["CountryKey", "YearKey", "IndicatorKey"],
    }
    # Tolerances: the rebuild is expected to be exact (maxdiff 0.0).
    # 0.01 absorbs at most 1 float64 ULP on the largest values
    # (industry value added up to ~1.7e13) if a future pandas version
    # rounds differently; a wrong formula or rounding rule differs by
    # far more. analysis_subset and the dimensions must match exactly.
    tol = {"FactCountryYear": 0.01, "FactCountryYear_Full": 0.01,
           "FactIndicator": 0.01, "FactIndicator_Full": 0.01}.get
    bad = 0
    for name, path in committed.items():
        new = tables[name].sort_values(
            sort_keys[name]).reset_index(drop=True)
        old = pd.read_csv(path).sort_values(
            sort_keys[name]).reset_index(drop=True)
        if list(new.columns) != list(old.columns):
            print(f"FAIL {name}: columns differ "
                  f"{list(new.columns)} vs {list(old.columns)}")
            bad += 1
            continue
        if len(new) != len(old):
            print(f"FAIL {name}: row count {len(new)} vs committed "
                  f"{len(old)} (expected {EXPECTED_ROWS[name]})")
            bad += 1
            continue
        if len(new) != EXPECTED_ROWS[name]:
            print(f"FAIL {name}: row count {len(new)} != expected "
                  f"{EXPECTED_ROWS[name]}")
            bad += 1
        maxdiff = 0.0
        ndiff = 0
        for col in new.columns:
            if pd.api.types.is_numeric_dtype(new[col]):
                a = new[col].to_numpy(dtype=float)
                b = old[col].to_numpy(dtype=float)
                diff = np.abs(a - b)
                both_nan = np.isnan(a) & np.isnan(b)
                maxdiff = max(maxdiff, float(np.nanmax(
                    np.where(both_nan, 0.0, diff))))
                ndiff += int(((diff > 1e-9) & ~both_nan).sum())
                ndiff += int((np.isnan(a) != np.isnan(b)).sum())
            elif not new[col].equals(old[col]):
                print(f"FAIL {name}: non-numeric column {col} differs")
                bad += 1
        t = tol(name, 0.0)
        status = "OK  " if maxdiff <= t + 1e-9 else "DIFF"
        if maxdiff > t + 1e-9:
            bad += 1
        print(f"{status} {name}: {len(new)} rows, max abs numeric "
              f"difference vs committed = {maxdiff:g} "
              f"(cells differing at all: {ndiff})")
    # Spot values (Germany; the numbers the paper and dashboard cite).
    fcy = tables["FactCountryYear"]
    deu = fcy[fcy.CountryKey == 1].set_index("YearKey")
    spots = [
        ("DEU manuf share 1991", deu.loc[1991, "ManufShare_Pct"], 24.62),
        ("DEU manuf share 2024", deu.loc[2024, "ManufShare_Pct"], 18.01),
        ("DEU manuf VA 1991 $bn", deu.loc[1991, "ManufVA_bnUSD"], 531.70),
        ("DEU manuf VA 2024 $bn", deu.loc[2024, "ManufVA_bnUSD"], 710.83),
        ("DEU industrial employment 1991 m",
         deu.loc[1991, "IndustrialEmployment_m"], 14.532),
        ("DEU industrial employment 2024 m",
         deu.loc[2024, "IndustrialEmployment_m"], 11.124),
    ]
    fcyf = tables["FactCountryYear_Full"]
    spots.append(("cross-section countries (n)",
                  float(len(fcyf)), 183.0))
    deu23 = fcyf[fcyf.CountryKey == 56].iloc[0]
    spots.append(("DEU 2023 manuf share (cross-section)",
                  deu23["ManufShare_Pct"], 18.94))
    spots.append(("DEU 2023 GDP per capita PPP",
                  deu23["GDPperCapita_PPP2021"], 63140.0))
    fi = tables["FactIndicator"]
    spots.append(("DEU industrial employment 1991 (key 14)",
                  float(fi[(fi.CountryKey == 1) & (fi.YearKey == 1991)
                           & (fi.IndicatorKey == 14)]["Value"].iloc[0]),
                  14.5317))
    for label, got, want in spots:
        ok = abs(got - want) <= 0.01
        print(f"{'OK  ' if ok else 'FAIL'} spot {label}: {got} "
              f"(expected {want})")
        bad += 0 if ok else 1
    # Known quirk, not a failure: FactIndicator_Full carries 9 duplicated
    # (country, 2023, indicator 1) rows (see module docstring).
    dups = int(tables["FactIndicator_Full"].duplicated(
        subset=["CountryKey", "YearKey", "IndicatorKey"]).sum())
    print(f"INFO FactIndicator_Full duplicated (country, year, indicator) "
          f"rows: {dups} (expected 9 — the panel/cross overlap, "
          f"identical values)")
    if dups != 9:
        print("FAIL FactIndicator_Full: expected 9 duplicated rows, "
              f"found {dups}")
        bad += 1
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--validate-only", action="store_true",
                    help="rebuild in memory and compare; write nothing")
    ap.add_argument("--out-dir", default=None,
                    help="write rebuilt files under DIR/data and "
                    "DIR/dashboard/powerbi/data instead of the repo")
    args = ap.parse_args(argv)
    frames = extract()
    print(f"extract: 13 panel files (340 rows each), 2 cross-country "
          f"files, country list ({len(frames['countries'])} entities)")
    tables = transform(frames)
    for name, df in tables.items():
        print(f"transform: {name}: {len(df)} rows")
    bad = validate(tables)
    if args.validate_only:
        print("validate-only: nothing written; "
              f"{'EXACT REPRODUCTION' if bad == 0 else f'{bad} check(s) failed'}")
        return 0 if bad == 0 else 1
    if bad:
        print(f"validation failed ({bad} check(s)); refusing to write")
        return 1
    if args.out_dir:
        root = Path(args.out_dir)
        load(tables, out_pb=root / "dashboard" / "powerbi" / "data",
             out_data=root / "data")
        print(f"load: CSVs written under {root}/")
    else:
        load(tables)
        print("load: CSVs written to data/ and dashboard/powerbi/data/")
    print("next: python src/build_db.py  (rebuilds industry.db + sql results)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
