"""Germany's industrial transition: manufacturing, employment and
productivity, 1991-2024.

Data: World Bank World Development Indicators (WDI), downloaded by
src/download_data.py into data/wb_*.csv. Main panel: Germany, France,
Italy, Poland, United Kingdom, United States, China, Japan, the EU-27
aggregate (EUU) and the world (WLD), 1991-2024. A cross-country panel
for 2023 supports the income regression.

The script:
  1. builds data/analysis_subset.csv (long panel, one row per
     country-year-indicator),
  2. computes every headline finding used in the README and the paper,
  3. writes the numbers to outputs/results.json so that no number in
     any document is typed by hand.
"""
import json
import numpy as np
import pandas as pd
import statsmodels.api as sm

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
PANEL = ["DEU", "FRA", "ITA", "POL", "GBR", "USA", "CHN", "JPN", "EUU", "WLD"]
YEARS = range(1991, 2025)


def cagr(first, last, n_years):
    return (last / first) ** (1 / n_years) - 1


def linfit(x, y):
    """Simple OLS: slope, intercept, Pearson r, R^2."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    slope, intercept = np.polyfit(x, y, 1)
    r = np.corrcoef(x, y)[0, 1]
    return slope, intercept, r, r ** 2


def main():
    frames = []
    for short, fname in FILES.items():
        df = pd.read_csv(f"data/{fname}")[["country", "iso_code", "year", "value"]]
        df = df.rename(columns={"value": short})
        frames.append(df)
    panel = frames[0]
    for df in frames[1:]:
        panel = panel.merge(df, on=["country", "iso_code", "year"], how="outer")
    panel = panel[panel.iso_code.isin(PANEL) & panel.year.isin(YEARS)]
    panel = panel.sort_values(["iso_code", "year"])
    panel.to_csv("data/analysis_subset.csv", index=False)

    de = panel[panel.iso_code == "DEU"].set_index("year")
    R = {"data_rows_germany": int(len(de.dropna(subset=["manuf_share_gdp"])))}
    R["panel_countries"] = PANEL

    # --- Finding 1: manufacturing share of GDP ------------------------------
    s = de["manuf_share_gdp"].dropna()
    R["manuf_share_1991"] = round(float(s.loc[1991]), 2)
    R["manuf_share_2024"] = round(float(s.loc[2024]), 2)
    R["manuf_share_change_pp"] = round(float(s.loc[2024] - s.loc[1991]), 2)
    R["manuf_share_max"] = round(float(s.max()), 2)
    R["manuf_share_max_year"] = int(s.idxmax())
    R["manuf_share_min"] = round(float(s.min()), 2)
    R["manuf_share_min_year"] = int(s.idxmin())
    slope, intercept, r, r2 = linfit(s.index, s)
    R["manuf_share_trend_pp_per_year"] = round(float(slope), 3)
    R["manuf_share_trend_r2"] = round(float(r2), 3)
    # first year the share fell below 20%
    below = s[s < 20]
    R["first_year_manuf_share_below_20"] = int(below.index.min()) if len(below) else None
    # decade means
    R["manuf_share_mean_1990s"] = round(float(s.loc[1991:1999].mean()), 2)
    R["manuf_share_mean_2010s"] = round(float(s.loc[2010:2019].mean()), 2)
    R["manuf_share_mean_2020s"] = round(float(s.loc[2020:2024].mean()), 2)

    # --- Finding 2: manufacturing value added (constant 2015 US$) -----------
    v = de["manuf_va_const_usd"].dropna() / 1e9  # billions
    R["manuf_va_1991_bn"] = round(float(v.loc[1991]), 1)
    R["manuf_va_2024_bn"] = round(float(v.loc[2024]), 1)
    R["manuf_va_max_bn"] = round(float(v.max()), 1)
    R["manuf_va_max_year"] = int(v.idxmax())
    R["manuf_va_change_1991_2024_pct"] = round(float((v.loc[2024] / v.loc[1991] - 1) * 100), 1)
    R["manuf_va_cagr_1991_2018_pct"] = round(float(cagr(v.loc[1991], v.loc[2018], 27)) * 100, 2)
    R["manuf_va_change_2018_2024_pct"] = round(float((v.loc[2024] / v.loc[2018] - 1) * 100), 1)
    R["manuf_va_change_peak_to_2024_pct"] = round(float((v.loc[2024] / v.max() - 1) * 100), 1)
    R["manuf_va_2023_bn"] = round(float(v.loc[2023]), 1)
    R["manuf_va_2008_bn"] = round(float(v.loc[2008]), 1)
    R["manuf_va_2009_bn"] = round(float(v.loc[2009]), 1)
    R["manuf_va_change_2009_pct"] = round(float((v.loc[2009] / v.loc[2008] - 1) * 100), 1)
    R["manuf_va_2019_bn"] = round(float(v.loc[2019]), 1)
    R["manuf_va_2020_bn"] = round(float(v.loc[2020]), 1)
    R["manuf_va_change_2020_pct"] = round(float((v.loc[2020] / v.loc[2019] - 1) * 100), 1)
    R["manuf_va_change_2019_pct"] = round(float((v.loc[2019] / v.loc[2018] - 1) * 100), 1)
    R["manuf_va_change_2023_pct"] = round(float((v.loc[2023] / v.loc[2022] - 1) * 100), 1)
    R["manuf_va_change_2024_pct"] = round(float((v.loc[2024] / v.loc[2023] - 1) * 100), 1)
    R["manuf_va_2022_bn"] = round(float(v.loc[2022]), 1)
    R["manuf_va_change_2022_pct"] = round(float((v.loc[2022] / v.loc[2021] - 1) * 100), 1)
    # annual growth stats
    growth = v.pct_change().dropna() * 100
    R["manuf_va_growth_mean_pct"] = round(float(growth.mean()), 2)
    R["manuf_va_worst_year"] = int(growth.idxmin())
    R["manuf_va_worst_growth_pct"] = round(float(growth.min()), 1)

    # --- Finding 3: industry share of GDP -----------------------------------
    ind = de["industry_share_gdp"].dropna()
    R["industry_share_1991"] = round(float(ind.loc[1991]), 2)
    R["industry_share_2024"] = round(float(ind.loc[2024]), 2)
    R["industry_share_change_pp"] = round(float(ind.loc[2024] - ind.loc[1991]), 2)
    slope, intercept, r, r2 = linfit(ind.index, ind)
    R["industry_share_trend_pp_per_year"] = round(float(slope), 3)
    R["industry_share_trend_r2"] = round(float(r2), 3)

    # --- Finding 4: employment structure ------------------------------------
    ei = de["emp_industry_share"].dropna()
    es = de["emp_services_share"].dropna()
    ea = de["emp_agri_share"].dropna()
    R["emp_industry_1991"] = round(float(ei.loc[1991]), 2)
    R["emp_industry_2024"] = round(float(ei.loc[2024]), 2)
    R["emp_industry_change_pp"] = round(float(ei.loc[2024] - ei.loc[1991]), 2)
    R["emp_services_1991"] = round(float(es.loc[1991]), 2)
    R["emp_services_2024"] = round(float(es.loc[2024]), 2)
    R["emp_services_change_pp"] = round(float(es.loc[2024] - es.loc[1991]), 2)
    R["emp_agri_1991"] = round(float(ea.loc[1991]), 2)
    R["emp_agri_2024"] = round(float(ea.loc[2024]), 2)
    # absolute industrial employment (derived): labour force x (1-unemp) x share
    employed = de["labour_force"] * (1 - de["unemployment_rate"] / 100)
    ind_emp = employed * de["emp_industry_share"] / 100 / 1e6  # millions
    R["industrial_employment_1991_m"] = round(float(ind_emp.loc[1991]), 2)
    R["industrial_employment_2024_m"] = round(float(ind_emp.loc[2024]), 2)
    R["industrial_employment_change_pct"] = round(
        float((ind_emp.loc[2024] / ind_emp.loc[1991] - 1) * 100), 1)
    R["industrial_employment_max_m"] = round(float(ind_emp.max()), 2)
    R["industrial_employment_max_year"] = int(ind_emp.idxmax())

    # --- Finding 5: productivity --------------------------------------------
    # (a) GDP per person employed (PPP), indexed 1991 = 100
    prod = de["gdp_per_person_employed_ppp"].dropna()
    R["gdp_per_worker_1991"] = round(float(prod.loc[1991]), 0)
    R["gdp_per_worker_2024"] = round(float(prod.loc[2024]), 0)
    R["gdp_per_worker_change_pct"] = round(float((prod.loc[2024] / prod.loc[1991] - 1) * 100), 1)
    R["gdp_per_worker_cagr_1991_2024_pct"] = round(float(cagr(prod.loc[1991], prod.loc[2024], 33)) * 100, 2)
    R["gdp_per_worker_cagr_1991_2010_pct"] = round(float(cagr(prod.loc[1991], prod.loc[2010], 19)) * 100, 2)
    R["gdp_per_worker_cagr_2010_2024_pct"] = round(float(cagr(prod.loc[2010], prod.loc[2024], 14)) * 100, 2)
    # (b) manufacturing VA per industrial worker (derived, industry
    #     employment used as proxy for manufacturing employment)
    va_per_worker = de["manuf_va_const_usd"] / (employed * de["emp_industry_share"] / 100)
    va_per_worker = va_per_worker.dropna()
    R["manuf_va_per_industrial_worker_1991"] = round(float(va_per_worker.loc[1991]), 0)
    R["manuf_va_per_industrial_worker_2024"] = round(float(va_per_worker.loc[2024]), 0)
    R["manuf_va_per_industrial_worker_change_pct"] = round(
        float((va_per_worker.loc[2024] / va_per_worker.loc[1991] - 1) * 100), 1)
    R["manuf_va_per_industrial_worker_max"] = round(float(va_per_worker.max()), 0)
    R["manuf_va_per_industrial_worker_max_year"] = int(va_per_worker.idxmax())
    R["manuf_va_per_industrial_worker_2018"] = round(float(va_per_worker.loc[2018]), 0)
    R["manuf_va_per_industrial_worker_change_1991_2018_pct"] = round(
        float((va_per_worker.loc[2018] / va_per_worker.loc[1991] - 1) * 100), 1)
    # correlation between the manufacturing share and GDP per capita
    joined = de[["manuf_share_gdp", "gdp_per_capita_const_usd"]].dropna()
    R["corr_manuf_share_gdp_pc_r"] = round(float(joined.corr().iloc[0, 1]), 3)
    # manufacturing VA per capita
    va_pc = de["manuf_va_const_usd"] / de["population"]
    R["manuf_va_per_capita_1991"] = round(float(va_pc.loc[1991]), 0)
    R["manuf_va_per_capita_2024"] = round(float(va_pc.loc[2024]), 0)
    R["manuf_va_per_capita_change_pct"] = round(
        float((va_pc.loc[2024] / va_pc.loc[1991] - 1) * 100), 1)

    # --- Finding 6: cross-country comparison, 2024 ---------------------------
    comp = {}
    for iso in ["DEU", "FRA", "ITA", "POL", "GBR", "JPN", "EUU"]:
        row = panel[(panel.iso_code == iso) & (panel.year == 2024)].iloc[0]
        row91 = panel[(panel.iso_code == iso) & (panel.year == 1991)].iloc[0]
        comp[iso] = {
            "country": row["country"],
            "manuf_share_2024": round(float(row["manuf_share_gdp"]), 2)
            if pd.notna(row["manuf_share_gdp"]) else None,
            "manuf_share_1991": round(float(row91["manuf_share_gdp"]), 2)
            if pd.notna(row91["manuf_share_gdp"]) else None,
            "industry_share_2024": round(float(row["industry_share_gdp"]), 2)
            if pd.notna(row["industry_share_gdp"]) else None,
            "emp_industry_2024": round(float(row["emp_industry_share"]), 2)
            if pd.notna(row["emp_industry_share"]) else None,
            "gdp_per_worker_2024": round(float(row["gdp_per_person_employed_ppp"]), 0)
            if pd.notna(row["gdp_per_person_employed_ppp"]) else None,
        }
        if comp[iso]["manuf_share_2024"] is not None and comp[iso]["manuf_share_1991"] is not None:
            comp[iso]["manuf_share_change_pp"] = round(
                comp[iso]["manuf_share_2024"] - comp[iso]["manuf_share_1991"], 2)
    R["comparison_2024"] = comp
    # EU vs Germany gap
    R["manuf_share_gap_deu_minus_eu_2024"] = round(
        comp["DEU"]["manuf_share_2024"] - comp["EUU"]["manuf_share_2024"], 2)
    R["manuf_share_gap_deu_minus_eu_1991"] = round(
        comp["DEU"]["manuf_share_1991"] - comp["EUU"]["manuf_share_1991"], 2)

    # --- Finding 7: high-tech exports ---------------------------------------
    ht = de["hightech_exports_share"].dropna()
    R["hightech_exports_2007"] = round(float(ht.loc[2007]), 2)
    R["hightech_exports_2024"] = round(float(ht.loc[2024]), 2)
    R["hightech_exports_change_pp"] = round(float(ht.loc[2024] - ht.loc[2007]), 2)
    R["hightech_exports_max"] = round(float(ht.max()), 2)
    R["hightech_exports_max_year"] = int(ht.idxmax())
    ht_comp = {}
    for iso in ["DEU", "FRA", "ITA", "POL", "GBR", "USA", "CHN", "JPN", "EUU"]:
        row = panel[(panel.iso_code == iso) & (panel.year == 2024)].iloc[0]
        ht_comp[iso] = round(float(row["hightech_exports_share"]), 2) \
            if pd.notna(row["hightech_exports_share"]) else None
    R["hightech_exports_2024_by_country"] = ht_comp

    # --- Finding 8: cross-country regression, 2023 ---------------------------
    m = pd.read_csv("data/wb_cross_manuf_share_2023.csv")[["iso_code", "value"]]
    g = pd.read_csv("data/wb_cross_gdp_pcap_ppp_2023.csv")[["iso_code", "value"]]
    cross = m.merge(g, on="iso_code", suffixes=("_manuf", "_gdp"))
    cross = cross.dropna()
    # keep real countries only: drop World Bank regional aggregates
    countries = pd.read_csv("data/wb_countries.csv")
    real = set(countries.loc[countries["region"] != "Aggregates", "iso_code"])
    cross = cross[cross["iso_code"].isin(real)]
    cross = cross[cross["value_gdp"] > 0]
    x = sm.add_constant(np.log(cross["value_gdp"]))
    model = sm.OLS(cross["value_manuf"], x).fit()
    R["cross_n"] = int(len(cross))
    R["cross_slope"] = round(float(model.params.iloc[1]), 3)
    R["cross_intercept"] = round(float(model.params.iloc[0]), 2)
    R["cross_r2"] = round(float(model.rsquared), 3)
    R["cross_p_slope"] = float(model.pvalues.iloc[1])
    R["cross_corr_r"] = round(float(np.corrcoef(np.log(cross["value_gdp"]),
                                                cross["value_manuf"])[0, 1]), 3)
    deu = cross[cross["iso_code"] == "DEU"].iloc[0]
    pred = float(model.params.iloc[0] + model.params.iloc[1] * np.log(deu["value_gdp"]))
    R["cross_deu_actual"] = round(float(deu["value_manuf"]), 2)
    R["cross_deu_predicted"] = round(pred, 2)
    R["cross_deu_residual"] = round(float(deu["value_manuf"] - pred), 2)
    R["cross_deu_gdp_pc_ppp_2023"] = round(float(deu["value_gdp"]), 0)
    # sensitivity: quadratic (inverted-U) specification
    lx = np.log(cross["value_gdp"])
    X2 = sm.add_constant(np.column_stack([lx, lx ** 2]))
    model2 = sm.OLS(cross["value_manuf"], X2).fit()
    R["cross_quad_r2"] = round(float(model2.rsquared), 3)
    R["cross_quad_p_log"] = float(model2.pvalues.iloc[1])
    R["cross_quad_p_log2"] = float(model2.pvalues.iloc[2])
    b1, b2 = float(model2.params.iloc[1]), float(model2.params.iloc[2])
    R["cross_quad_peak_gdp_pc_ppp"] = round(float(np.exp(-b1 / (2 * b2))), 0)
    pred2 = model2.predict(X2)
    deu_idx = cross.index[cross["iso_code"] == "DEU"][0]
    R["cross_quad_deu_residual"] = round(
        float(deu["value_manuf"] - pred2[list(cross.index).index(deu_idx)]), 2)
    R["cross_top_manuf_2023"] = [
        {"iso": r["iso_code"], "share": round(float(r["value_manuf"]), 2)}
        for _, r in cross.nlargest(5, "value_manuf").iterrows()]
    cross.to_csv("outputs/cross_country_2023.csv", index=False)

    with open("outputs/results.json", "w") as f:
        json.dump(R, f, indent=2)
    de.reset_index().to_csv("outputs/germany_yearly.csv", index=False)
    print(json.dumps(R, indent=2))


if __name__ == "__main__":
    main()
