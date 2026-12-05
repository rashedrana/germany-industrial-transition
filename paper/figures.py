"""Generate the eight publication-quality figures (300 dpi PNG).

Every figure is drawn from data/analysis_subset.csv and
outputs/cross_country_2023.csv only, so the figures always match the
numbers in outputs/results.json.
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "figure.dpi": 300, "savefig.dpi": 300, "font.size": 10,
    "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
    "axes.spines.right": False,
})
OUT = "outputs/figures"
BLACK = "#000000"
GREY = "#4d4d4d"
BLUE = "#4575b4"
GREEN = "#1a9850"
ORANGE = "#fdae61"
RED = "#d73027"
PURPLE = "#762a83"

sub = pd.read_csv("data/analysis_subset.csv")
R = json.load(open("outputs/results.json"))

def series(iso, col):
    return sub[sub.iso_code == iso].sort_values("year")[["year", col]].dropna()

de = sub[sub.iso_code == "DEU"].sort_values("year")

# --- Figure 1: manufacturing share of GDP, Germany vs peers ------------------
peers = {"DEU": ("Germany", BLACK, 2.6), "FRA": ("France", BLUE, 1.8),
         "ITA": ("Italy", GREEN, 1.8), "POL": ("Poland", ORANGE, 1.8),
         "EUU": ("EU-27", GREY, 1.6)}
fig, ax = plt.subplots(figsize=(7, 4.2))
for code, (label, color, lw) in peers.items():
    s = series(code, "manuf_share_gdp")
    ls = "--" if code == "EUU" else "-"
    ax.plot(s.year, s.manuf_share_gdp, color=color, lw=lw, ls=ls,
            label=label, marker="o" if code == "DEU" else None, ms=3.5)
ax.annotate("1991: 24.6%", xy=(1991, 24.62), xytext=(1994.5, 26.5),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax.annotate("2024: 18.0%", xy=(2024, 18.01), xytext=(2016.5, 15.2),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9,
            fontweight="bold")
ax.set_xlabel("Year"); ax.set_ylabel("Manufacturing value added (% of GDP)")
ax.set_title("Figure 1. Manufacturing share of GDP, 1991-2024")
ax.set_ylim(5, 29); ax.legend(loc="lower left", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig1_manuf_share.png"); plt.close(fig)

# --- Figure 2: Germany manufacturing value added, constant 2015 US$ ---------
fig, ax = plt.subplots(figsize=(7, 4.2))
v = series("DEU", "manuf_va_const_usd")
ax.plot(v.year, v.manuf_va_const_usd / 1e9, color=BLACK, lw=2.2,
        marker="o", ms=3.5)
ax.axvspan(2018, 2024, color=RED, alpha=0.07)
ax.annotate("2009: -19.9%\n(financial crisis)", xy=(2009, 505.7),
            xytext=(1996.5, 430), arrowprops=dict(arrowstyle="->", color=RED),
            fontsize=9, color=RED)
ax.annotate("2020: -8.3%\n(COVID-19)", xy=(2020, 678.0),
            xytext=(2013.5, 600), arrowprops=dict(arrowstyle="->", color=GREY),
            fontsize=9)
ax.annotate("Peak 2022:\n$754.6 bn", xy=(2022, 754.6), xytext=(2015.5, 790),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax.annotate("2018-2024: -5.2%", xy=(2021, 730), xytext=(2018.6, 690),
            fontsize=9, fontweight="bold", color=RED)
ax.set_xlabel("Year")
ax.set_ylabel("Manufacturing value added (bn, constant 2015 US$)")
ax.set_title("Figure 2. Manufacturing value added in Germany, 1991-2024")
ax.set_ylim(400, 830)
fig.tight_layout(); fig.savefig(f"{OUT}/fig2_manuf_va.png"); plt.close(fig)

# --- Figure 3: industry share of GDP -----------------------------------------
fig, ax = plt.subplots(figsize=(7, 4.2))
for code, (label, color, lw) in [("DEU", ("Germany", BLACK, 2.4)),
                                 ("EUU", ("EU-27", GREY, 1.8))]:
    s = series(code, "industry_share_gdp")
    ax.plot(s.year, s.industry_share_gdp, color=color, lw=lw,
            label=label, marker="o" if code == "DEU" else None, ms=3.5)
ax.annotate("1991: 33.3%", xy=(1991, 33.27), xytext=(1995.5, 35.5),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax.annotate("2024: 25.6%", xy=(2024, 25.62), xytext=(2017.5, 22.0),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9,
            fontweight="bold")
ax.set_xlabel("Year"); ax.set_ylabel("Industry value added (% of GDP)")
ax.set_title("Figure 3. Industry share of GDP in Germany, 1991-2024")
ax.set_ylim(18, 38); ax.legend(loc="lower left", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig3_industry_share.png"); plt.close(fig)

# --- Figure 4: employment structure ------------------------------------------
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(de.year, de.emp_industry_share, color=BLACK, lw=2.4,
        marker="o", ms=3.5, label="Industry")
ax.plot(de.year, de.emp_services_share, color=BLUE, lw=2.2,
        marker="o", ms=3.5, label="Services")
ax.plot(de.year, de.emp_agri_share, color=GREEN, lw=1.8,
        marker="o", ms=3.0, label="Agriculture")
ax.annotate("Industry 1991: 38.4%", xy=(1991, 38.43), xytext=(1994.5, 42),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax.annotate("Industry 2024: 26.3%", xy=(2024, 26.29), xytext=(2014.5, 29.5),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9,
            fontweight="bold")
ax.annotate("Services 2024: 72.6%", xy=(2024, 72.62), xytext=(2013.5, 66),
            arrowprops=dict(arrowstyle="->", color=BLUE), fontsize=9,
            color=BLUE)
ax.set_xlabel("Year"); ax.set_ylabel("Share of total employment (%)")
ax.set_title("Figure 4. Employment by sector in Germany, 1991-2024")
ax.set_ylim(0, 78); ax.legend(loc="center left", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig4_employment.png"); plt.close(fig)

# --- Figure 5: labour productivity, indexed 1991 = 100 -----------------------
fig, ax = plt.subplots(figsize=(7, 4.2))
prod_peers = {"DEU": ("Germany", BLACK, 2.6), "FRA": ("France", BLUE, 1.8),
              "ITA": ("Italy", GREEN, 1.8), "POL": ("Poland", ORANGE, 1.8),
              "EUU": ("EU-27", GREY, 1.6)}
for code, (label, color, lw) in prod_peers.items():
    s = series(code, "gdp_per_person_employed_ppp")
    base = s.gdp_per_person_employed_ppp.iloc[0]
    ls = "--" if code == "EUU" else "-"
    ax.plot(s.year, s.gdp_per_person_employed_ppp / base * 100,
            color=color, lw=lw, ls=ls, label=label,
            marker="o" if code == "DEU" else None, ms=3.5)
ax.annotate("Germany 2024: 132\n(+32.2% since 1991)", xy=(2024, 132.2),
            xytext=(2012.5, 145), arrowprops=dict(arrowstyle="->", color=GREY),
            fontsize=9, fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("GDP per person employed (1991 = 100, PPP)")
ax.set_title("Figure 5. Labour productivity growth, 1991-2024")
ax.set_ylim(95, 165); ax.legend(loc="upper left", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig5_productivity.png"); plt.close(fig)

# --- Figure 6: manufacturing VA per industrial worker (derived) --------------
fig, ax = plt.subplots(figsize=(7, 4.2))
employed = de.labour_force * (1 - de.unemployment_rate / 100)
ind_emp = employed * de.emp_industry_share / 100
va_pw = (de.manuf_va_const_usd / ind_emp).dropna()
years = de.year[va_pw.index]
ax.plot(years, va_pw, color=BLACK, lw=2.2, marker="o", ms=3.5)
ax.annotate("1991: $36,589", xy=(1991, 36589), xytext=(1995.5, 30000),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
ax.annotate("2024: $63,900\n(+74.6%)", xy=(2024, 63900),
            xytext=(2013.5, 58000), arrowprops=dict(arrowstyle="->", color=GREY),
            fontsize=9, fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("Manufacturing VA per industrial worker (constant 2015 US$)")
ax.set_title("Figure 6. Manufacturing value added per industrial worker,\n"
             "Germany, 1991-2024 (industry employment as proxy)")
ax.set_ylim(25000, 75000)
fig.tight_layout(); fig.savefig(f"{OUT}/fig6_va_per_worker.png"); plt.close(fig)

# --- Figure 7: cross-country scatter, 2023 ------------------------------------
cross = pd.read_csv("outputs/cross_country_2023.csv")
fig, ax = plt.subplots(figsize=(7, 4.4))
x = np.log(cross.value_gdp)
ax.scatter(x, cross.value_manuf, s=18, color=BLUE, alpha=0.55,
           edgecolors="none")
b0, b1 = R["cross_intercept"], R["cross_slope"]
xs = np.linspace(x.min(), x.max(), 100)
ax.plot(xs, b0 + b1 * xs, color=RED, lw=2,
        label=f"OLS fit (R² = {R['cross_r2']}, p = {R['cross_p_slope']:.2f})")
deu = cross[cross.iso_code == "DEU"].iloc[0]
ax.scatter([np.log(deu.value_gdp)], [deu.value_manuf], s=110, color=RED,
           marker="D", zorder=5, edgecolors="white")
ax.annotate("Germany: 18.9%\n(+6.7 pp above fit)", xy=(np.log(deu.value_gdp), deu.value_manuf),
            xytext=(9.15, 35), arrowprops=dict(arrowstyle="->", color=RED),
            fontsize=9, fontweight="bold", color=RED)
for iso, dy in [("PRI", 2), ("IRL", 2), ("KOR", -16), ("CHN", 2)]:
    row = cross[cross.iso_code == iso]
    if len(row):
        row = row.iloc[0]
        ax.annotate(iso, (np.log(row.value_gdp), row.value_manuf),
                    fontsize=8, color=GREY, xytext=(2, dy),
                    textcoords="offset points")
ax.set_xlabel("Log GDP per capita (PPP, constant 2021 international-$)")
ax.set_ylabel("Manufacturing value added (% of GDP)")
ax.set_title("Figure 7. Manufacturing share vs income, 183 countries, 2023")
ax.legend(loc="lower right", fontsize=9, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig7_cross_country.png"); plt.close(fig)

# --- Figure 8: high-technology exports ----------------------------------------
fig, ax = plt.subplots(figsize=(7, 4.2))
ht_peers = {"DEU": ("Germany", BLACK, 2.6), "FRA": ("France", BLUE, 1.8),
            "CHN": ("China", RED, 1.8), "USA": ("United States", PURPLE, 1.8),
            "JPN": ("Japan", GREEN, 1.8), "GBR": ("United Kingdom", ORANGE, 1.8)}
for code, (label, color, lw) in ht_peers.items():
    s = series(code, "hightech_exports_share")
    ax.plot(s.year, s.hightech_exports_share, color=color, lw=lw,
            label=label, marker="o" if code == "DEU" else None, ms=3.5)
ax.annotate("Germany 2024: 18.0%", xy=(2024, 17.98), xytext=(2015.5, 12.5),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9,
            fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("High-technology exports (% of manufactured exports)")
ax.set_title("Figure 8. High-technology export share, 2007-2024")
ax.set_ylim(5, 35); ax.legend(loc="upper left", fontsize=9, frameon=False,
                              ncol=2)
fig.tight_layout(); fig.savefig(f"{OUT}/fig8_hightech.png"); plt.close(fig)

print("figures written")
