"""Dinamik karbon yogunlugu - sekiller (dergi bicimi). Girdi: cikti/*.csv"""
import os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import viz
from viz import SERIES, TEXT2, fig, panel, year_axis, save, W1, W15, W2
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
OUT = os.path.join(HERE, "cikti")
H = pd.read_csv(os.path.join(OUT, "saatlik_karbon_yogunlugu.csv"), parse_dates=["ts"])
T1 = pd.read_csv(os.path.join(OUT, "T1_yillik_ozet.csv"))
T2 = pd.read_csv(os.path.join(OUT, "T2_kaynak_katkilari.csv"))
T3 = pd.read_csv(os.path.join(OUT, "T3_gun_ici_profil_mevsim.csv"))
T3b = pd.read_csv(os.path.join(OUT, "T3b_gun_ici_profil_yil.csv"))
HM = pd.read_csv(os.path.join(OUT, "T3c_isi_haritasi_ay_saat.csv"), index_col=0)
T4 = pd.read_csv(os.path.join(OUT, "T4_aylik.csv"))
T6b = pd.read_csv(os.path.join(OUT, "T6b_yenilenebilir_dilim.csv"))
T7 = pd.read_csv(os.path.join(OUT, "T7_degiskenlik.csv"))
T7b = pd.read_csv(os.path.join(OUT, "T7b_gunluk.csv"), parse_dates=["date"])
T9 = pd.read_csv(os.path.join(OUT, "T9_dogrulama_ember_yillik.csv"))
T9b = pd.read_csv(os.path.join(OUT, "T9b_dogrulama_ember_aylik.csv"))
T11 = pd.read_csv(os.path.join(OUT, "T11_dogrulama_etkb.csv"))
DIRECT, LC, GRID, REN = SERIES[1], SERIES[0], SERIES[3], SERIES[2]
FULL = T1[T1.year <= 2025]
yrs = FULL.year.astype(int).tolist()

# Fig 6: saatlik seri + aylik ortalama (tek panel)
f, ax = fig(W2, 2.8)
h = H[H.year <= 2025]
ax.plot(h.ts, h.CI, color=DIRECT, linewidth=0.25, alpha=0.35)
m = T4[T4.year <= 2025].copy(); m["t"] = pd.to_datetime(dict(year=m.year, month=m.month, day=15))
ax.plot(m.t, m.CI_gw, color="black", linewidth=1.4, label="Monthly generation-weighted mean (direct)")
ax.plot(m.t, m.CI_lc_gw, color=LC, linewidth=1.2, linestyle="--", label="Monthly generation-weighted mean (life-cycle)")
ax.set_ylabel("Carbon intensity (kg CO$_2$(e) MWh$^{-1}$)"); ax.set_ylim(100, 700); ax.grid(True, axis="y")
ax.set_xlim(pd.Timestamp("2020-01-01"), pd.Timestamp("2026-01-01")); ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2020, 2026)]); ax.set_xticklabels([str(y) for y in range(2020, 2026)])
ax.legend(loc="lower left", fontsize=6.5)
save(f, os.path.join(OUT, "Fig6_saatlik_aylik_seri.png"))

# Fig 2: yillik uretim agirlikli CI, setler ve seri kurgulari (tek panel)
f, ax = fig(W15, 3.0)
ax.plot(yrs, FULL.CI_direct_gw, "-o", color=DIRECT, label="Direct, MENR factors (set A)")
ax.plot(yrs, FULL.CI_B_gw, "-.v", color=SERIES[6], mfc="white", markersize=3.5, label="Direct, IPCC default factors (set B)")
ax.plot(yrs, FULL.CI_lc_gw, "--s", color=LC, label="Life-cycle (set C)")
ax.plot(T9[T9.year <= 2025].year, T9[T9.year <= 2025].ember_CI_lc, "-D", color=GRID, mfc="white", label="Ember annual (life-cycle)")
e_ = T11[T11.etkb_basis == "brut"]; ax.plot(e_.year, e_.etkb_national_CO2, "X", color="black", markersize=5, linestyle="none", label="MENR national generation factor (gross basis)")
year_axis(ax, yrs); ax.set_ylim(300, 600); ax.set_ylabel("Annual generation-weighted CI (kg CO$_2$(e) MWh$^{-1}$)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, fontsize=6.3, frameon=False, handlelength=2.2)
save(f, os.path.join(OUT, "Fig2_yillik_ci.png"))

# Fig 4: isi haritasi ay x saat (2020-2025 ortalamasi) + (b) yillara gore gun ici profil
f, axes = fig(W2, 3.0, ncols=2, gridspec_kw={"width_ratios": [1.3, 1], "wspace": 0.55})
ax = axes[0]
cmap = LinearSegmentedColormap.from_list("ci", ["#1b7837", "#f7f7f7", "#b2182b"])
im = ax.imshow(HM.values, aspect="auto", cmap=cmap, origin="lower", vmin=280, vmax=540)
ax.set_xticks(range(0, 24, 3)); ax.set_xticklabels([f"{h:02d}" for h in range(0, 24, 3)]); ax.set_yticks(range(12)); ax.set_yticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
ax.set_xlabel("Hour of day (UTC+3)"); ax.grid(False)
cb = f.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("Mean direct CI, 2020-2025 (kg CO$_2$ MWh$^{-1}$)", fontsize=7); cb.ax.tick_params(labelsize=6.5)
panel(ax, 0, x=-0.1)
ax = axes[1]
cols = [SERIES[5], SERIES[0], SERIES[2], SERIES[3], SERIES[4], SERIES[1], SERIES[6], SERIES[7]]
for i, y in enumerate(yrs):
    p = T3b[T3b.year == y]
    ax.plot(p.hour, p.CI_mean, color=cols[i % len(cols)], linewidth=1.1, label=str(y))
ax.set_xticks(range(0, 24, 3)); ax.set_xlabel("Hour of day (UTC+3)"); ax.set_ylabel("Mean direct CI (kg CO$_2$ MWh$^{-1}$)")
ax.legend(ncol=2, fontsize=6, loc="upper right"); panel(ax, 1, x=-0.2)
save(f, os.path.join(OUT, "Fig5_isi_haritasi_gunici.png"))

# Fig 3: mevsimsel gun ici profil (p10-p90 bandi) 2x2
f, axes = fig(W2, 3.8, ncols=2, nrows=2, sharex=True, sharey=True)
for i, (ax, s) in enumerate(zip(axes.ravel(), ["Winter", "Spring", "Summer", "Autumn"])):
    p = T3[T3.season == s]
    ax.fill_between(p.hour, p.CI_p10, p.CI_p90, color=DIRECT, alpha=0.18, linewidth=0, label="10th-90th percentile")
    ax.plot(p.hour, p.CI_mean, color=DIRECT, label="Mean, direct")
    ax.plot(p.hour, p.CI_lc_mean, color=LC, linestyle="--", label="Mean, life-cycle")
    ax2 = ax.twinx(); ax2.grid(False); ax2.plot(p.hour, 100 * p.vre_share, color=REN, linewidth=1, label="Wind + solar share (right)")
    ax2.set_ylim(0, 40); ax2.spines["right"].set_visible(True)
    if i % 2 == 1: ax2.set_ylabel("Wind + solar share (%)")
    else: ax2.set_yticklabels([])
    ax.set_title(s, loc="left", fontsize=8.5); ax.set_xticks(range(0, 24, 4)); panel(ax, i, x=-0.16)
    if i == 0:
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=6, loc="lower left")
axes[1, 0].set_xlabel("Hour of day (UTC+3)"); axes[1, 1].set_xlabel("Hour of day (UTC+3)")
axes[0, 0].set_ylabel("CI (kg CO$_2$(e) MWh$^{-1}$)"); axes[1, 0].set_ylabel("CI (kg CO$_2$(e) MWh$^{-1}$)")
f.tight_layout(); save(f, os.path.join(OUT, "Fig4_mevsimsel_gunici.png"))

# Fig 1 ve Fig 3: uretim paylari / emisyon paylari (dogrudan), yillik yigilmis (ayri sekiller)
order = ["Lignite", "Hard coal", "Gas", "Oil", "Hydro (dam)", "Hydro (run-of-river)", "Wind", "Solar", "Geothermal", "Biomass", "Waste heat"]
ccol = {"Lignite": "#4d4d4d", "Hard coal": "#000000", "Gas": SERIES[1], "Oil": "#8c510a", "Hydro (dam)": SERIES[0], "Hydro (run-of-river)": SERIES[5], "Wind": SERIES[2], "Solar": SERIES[3], "Geothermal": SERIES[4], "Biomass": "#7fbf7b", "Waste heat": "#bbbbbb"}
agg = T2.groupby(["year", "category"]).agg(gen_share=("gen_share", "sum"), emis_share_direct=("emis_share_direct", "sum")).reset_index()
for col, ttl, fname in [("gen_share", "Share of generation (%)", "Fig1_uretim_paylari.png"), ("emis_share_direct", "Share of direct CO$_2$ emissions (%)", "Fig3_emisyon_paylari.png")]:
    f, ax = fig(W15, 3.0)
    bottom = np.zeros(len(yrs))
    for cat in order:
        v = np.array([agg[(agg.year == y) & (agg.category == cat)][col].sum() for y in yrs]) * 100
        ax.bar(yrs, v, bottom=bottom, color=ccol[cat], width=0.7, linewidth=0, label=cat); bottom += v
    year_axis(ax, yrs); ax.set_ylabel(ttl); ax.set_ylim(0, 100)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=6.3, frameon=False)
    save(f, os.path.join(OUT, fname))

# Fig 5: CI vs yenilenebilir payi (hexbin) + dilim ortalamalari
f, ax = fig(W15, 3.0)
hb = ax.hexbin(100 * h.ren_share, h.CI, gridsize=55, cmap="Greys", mincnt=1, linewidths=0)
b = T6b.copy(); b["mid"] = [np.mean([float(x) for x in s.strip("()[]").split(",")]) * 100 for s in b.ren_bin]
ax.errorbar(b.mid, b.CI_mean, yerr=[b.CI_mean - b.CI_p10, b.CI_p90 - b.CI_mean], fmt="o", color=DIRECT, ecolor=DIRECT, elinewidth=1, capsize=2, markersize=4, label="Mean of hours in each 10-point renewable-share bin")
ax.set_xlabel("Renewable share of hourly generation (%)"); ax.set_ylabel("Direct CI (kg CO$_2$ MWh$^{-1}$)")
cb = f.colorbar(hb, ax=ax, fraction=0.04, pad=0.02); cb.set_label("Hours", fontsize=7); cb.ax.tick_params(labelsize=6.5)
ax.legend(loc="upper right", fontsize=6.5)
save(f, os.path.join(OUT, "Fig7_yenilenebilir_iliskisi.png"))

# Fig 6: degiskenlik: (a) gunluk aralik dagilimi yillara gore (box) (b) saatlik rampa dagilimi
f, axes = fig(W2, 2.8, ncols=2)
ax = axes[0]
data = [T7b[T7b.year == y]["range"].values for y in yrs]
bp = ax.boxplot(data, tick_labels=yrs, showfliers=False, widths=0.6, patch_artist=True, medianprops=dict(color="black"))
for p_ in bp["boxes"]: p_.set(facecolor=DIRECT, alpha=0.35, linewidth=0.6)
ax.set_ylabel("Daily range of direct CI (kg CO$_2$ MWh$^{-1}$)"); panel(ax, 0); plt.setp(ax.get_xticklabels(), rotation=45)
ax = axes[1]
d = h.CI.diff().abs().dropna()
ax.hist(d, bins=np.arange(0, d.max() + 2, 2), color=DIRECT, alpha=0.8, linewidth=0)
ax.set_xlabel("Absolute hour-to-hour change in CI (kg CO$_2$ MWh$^{-1}$)"); ax.set_ylabel("Hours, 2020-2025"); panel(ax, 1)
save(f, os.path.join(OUT, "Fig8_degiskenlik.png"))

# Fig 7: dogrulama: aylik EPIAS yasam dongusu vs Ember
f, axes = fig(W2, 2.8, ncols=2, gridspec_kw={"width_ratios": [1.6, 1]})
ax = axes[0]
v = T9b.copy(); v["t"] = pd.to_datetime(dict(year=v.year, month=v.month, day=15))
ax.plot(v.t, v.ember_CI_lc, "-", color=GRID, label="Ember monthly (life-cycle)")
ax.plot(v.t, v.CI_lc_gw, "-", color=LC, label="This study, set C (life-cycle, AR5 medians)")
ax.plot(v.t, v.CI_gw, "--", color=DIRECT, label="This study, set A (direct, MENR factors)")
ax.set_ylabel("Monthly CI (kg CO$_2$(e) MWh$^{-1}$)"); ax.set_ylim(230, 700); ax.legend(fontsize=6.3, loc="upper left", ncol=1); panel(ax, 0, x=-0.09)
ax = axes[1]
ax.scatter(v.ember_CI_lc, v.CI_lc_gw, s=10, color=LC, alpha=0.7, linewidth=0)
lim = [250, 650]; ax.plot(lim, lim, "-", color="black", linewidth=0.6); ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("Ember monthly CI (kg CO$_2$e MWh$^{-1}$)"); ax.set_ylabel("This study, set C (kg CO$_2$e MWh$^{-1}$)")
r = np.corrcoef(v.ember_CI_lc, v.CI_lc_gw)[0, 1]; ax.text(0.04, 0.92, f"r = {r:.3f}\nn = {len(v)} months", transform=ax.transAxes, fontsize=7)
panel(ax, 1, x=-0.25)
save(f, os.path.join(OUT, "Fig9_dogrulama.png"))
print("ok")
