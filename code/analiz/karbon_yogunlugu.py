"""Turkiye elektrik uretiminde dinamik karbon yogunlugu - ana analiz.
Donem : 2020-01-01 - 2025-12-31 (ham dosyalar 2018-2026 saatlerini icerir; PERIOD ile kirpilir)
Girdi : ../veri/epias_uevm_saatlik.csv (UEVM; net veris, lisanssiz dahil) ve ../veri/epias_rt_gen_saatlik.csv (gercek zamanli uretim, lisansli)
        BIRINCIL SERI = HIBRIT: termik kaynaklar gercek zamanli seriden (ETKB brut bazli faktorlerle uyumlu), diger kaynaklar UEVM'den. Duyarlilik: tam UEVM, tam gercek zamanli.
        ../veri/faktorler/emisyon_faktorleri.csv (faktor setleri A-G, kaynakli; BIRINCIL Set A = ETKB-EVCED FRM-042 yakit bazli, yila ozgu, brut uretim bazli)
        ../veri/faktorler/etkb_ulusal_faktorler.csv (ETKB ulusal uretim / tuketim noktasi faktorleri 2020-2023, dogrulama)
        ../veri/ember/ember_turkiye_aylik.csv, ../veri/ember/ember_turkiye_2008_2025.csv (dogrulama)
Denklem: CI_t = sum_i G_it EF_i / sum_i G_it   (uretim agirlikli saatlik karbon yogunlugu; pay/payda ayni kaynak kumesi; ithalat haric)
Cikti : cikti/*.csv
        T6 regresyonlari: Denk. 3, EKK; standart hatalar HC1 ve Newey-West (168 saat)
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
VERI = os.path.join(HERE, "..", "veri")
OUT = os.path.join(HERE, "cikti"); os.makedirs(OUT, exist_ok=True)
SOURCES = ["naturalGas", "dammedHydro", "lignite", "river", "importCoal", "wind", "sun", "fueloil", "geothermal",
           "asphaltiteCoal", "blackCoal", "biomass", "naphta", "lng", "wasteheat"]        # importExport haric
CAT = {"naturalGas": "Gas", "lng": "Gas", "lignite": "Lignite", "asphaltiteCoal": "Lignite", "importCoal": "Hard coal", "blackCoal": "Hard coal",
       "fueloil": "Oil", "naphta": "Oil", "biomass": "Biomass", "wasteheat": "Waste heat", "geothermal": "Geothermal",
       "dammedHydro": "Hydro (dam)", "river": "Hydro (run-of-river)", "wind": "Wind", "sun": "Solar"}
REN = ["dammedHydro", "river", "wind", "sun", "geothermal", "biomass"]
VRE = ["wind", "sun"]
FOSSIL = ["naturalGas", "lng", "lignite", "asphaltiteCoal", "importCoal", "blackCoal", "fueloil", "naphta"]
YEARS_FULL = list(range(2020, 2026))     # analiz donemi: 2020-2025 tam yillar (ETKB faktor donemi 2020-2023 + son form 2024-2025)
PERIOD = ("2020-01-01 00:00", "2025-12-31 23:00")


UEVM_MAP = {"dam": "dammedHydro", "importedCoal": "importCoal", "asphaltite": "asphaltiteCoal", "stoneCoal": "blackCoal", "naphtha": "naphta", "other": "wasteheat"}


def load(path):
    d = pd.read_csv(path).rename(columns=UEVM_MAP)
    if "internationalImport" in d.columns:   # uevm: net ithalat
        d["importExport"] = pd.to_numeric(d.internationalImport, errors="coerce").fillna(0) - pd.to_numeric(d.internationalExport, errors="coerce").fillna(0)
    d["ts"] = pd.to_datetime(d["date"].str[:19])         # yerel saat (TRT, UTC+3, DST yok 2016 sonrasi)
    d = d.sort_values("ts").drop_duplicates("ts")
    d = d[(d.ts >= PERIOD[0]) & (d.ts <= PERIOD[1])].copy()        # analiz donemi disindaki saatler (2018-2019, 2026) dislanir
    for c in SOURCES + ["total", "importExport"]:
        d[c] = pd.to_numeric(d.get(c, 0), errors="coerce").fillna(0.0)
    d["gen_sum"] = d[SOURCES].sum(axis=1)
    return d


# Iki seri: UEVM (uzlastirmaya esas veris; net, lisanssiz uretim dahil) ve gercek zamanli uretim (lisansli santraller; termik kaynaklarda brute yakin).
UEVM_DF = load(os.path.join(VERI, "epias_uevm_saatlik.csv"))
RTG = load(os.path.join(VERI, "epias_rt_gen_saatlik.csv"))
# Birincil (hibrit) seri: termik kaynaklar gercek zamanli seriden (ETKB'nin brut uretim bazli faktorleriyle uyumlu),
# yenilenebilir ve diger kaynaklar UEVM'den (lisanssiz gunes yalnizca burada). Duyarlilik: tam UEVM ve tam gercek zamanli seri.
THERMAL = list(FOSSIL)
rt = UEVM_DF.merge(RTG[["ts"] + THERMAL], on="ts", how="inner", suffixes=("", "_rt"))
for c in THERMAL:
    rt[c] = rt[c + "_rt"]
rt = rt.drop(columns=[c + "_rt" for c in THERMAL])
rt["gen_sum"] = rt[SOURCES].sum(axis=1)
uevm = RTG      # eski degisken adi (asagida gercek zamanli seri icin kullanilir)

# ---- veri kalitesi
full_index = pd.date_range(rt.ts.min(), rt.ts.max(), freq="h")
missing = full_index.difference(rt.ts)
dq = dict(first=str(rt.ts.min()), last=str(rt.ts.max()), hours=len(rt), expected=len(full_index), missing=len(missing),
          zero_total_hours=int((rt.gen_sum <= 0).sum()), neg_source_cells=int((rt[SOURCES] < 0).sum().sum()),
          uevm_mean_abs_total_minus_sum_MWh=float((UEVM_DF.total - UEVM_DF.gen_sum - UEVM_DF.importExport).abs().mean()),
          uevm_median_rel_gap_total_vs_sum_plus_import=float(((UEVM_DF.total - UEVM_DF.gen_sum - UEVM_DF.importExport) / UEVM_DF.total).abs().median()),
          thermal_rtg_over_uevm=float(rt[THERMAL].sum().sum() / UEVM_DF[THERMAL].sum().sum()))
pd.DataFrame([dq]).to_csv(os.path.join(OUT, "T0_veri_kalitesi.csv"), index=False)
pd.Series(missing).to_csv(os.path.join(OUT, "T0b_eksik_saatler.csv"), index=False)
# T0c iki serinin saat hizalamasi: saat damgasi ofsetleri, eslesen saatler ve saatlik degisimlerin gecikmeli korelasyonu
def _offsets(d):
    return ";".join(sorted(d.date.str[19:].unique()))
_m = UEVM_DF.set_index("ts").join(RTG.set_index("ts"), lsuffix="_ue", rsuffix="_rt", how="inner")
_al = dict(offsets_uevm=_offsets(UEVM_DF), offsets_rt=_offsets(RTG), hours_uevm=len(UEVM_DF), hours_rt=len(RTG), hours_matched=len(_m),
           dup_uevm=int(UEVM_DF.ts.duplicated().sum()), dup_rt=int(RTG.ts.duplicated().sum()))
for _lab, _cols in [("thermal", THERMAL), ("wind", ["wind"]), ("solar", ["sun"])]:
    _a = _m[[c + "_rt" for c in _cols]].sum(axis=1).diff(); _b = _m[[c + "_ue" for c in _cols]].sum(axis=1).diff()
    for _k in (-2, -1, 0, 1, 2):
        _al[f"r_{_lab}_lag{_k:+d}"] = float(_a.corr(_b.shift(_k)))
pd.DataFrame([_al]).to_csv(os.path.join(OUT, "T0c_seri_hizalama.csv"), index=False)

# ---- faktorler
F = pd.read_csv(os.path.join(VERI, "faktorler", "emisyon_faktorleri.csv"))
YEARLY_SETS = ["A_ETKB_direct"]
SETS = {}
for s, g in F[~F.set.isin(YEARLY_SETS)].groupby("set"):
    SETS[s] = dict(zip(g.epias_kaynak, g.deger_kgCO2e_per_MWh))
# Set A: ETKB yakit bazli faktorler, yila ozgu (formlar 2020-2023). 2018-2019 icin 2020 formu, 2024-2026 icin 2023 formu kullanilir (en yakin yil).
ETKB_YEARS = [2020, 2021, 2022, 2023]


def nearest_year(y):
    return min(ETKB_YEARS, key=lambda e: (abs(e - y), e))


fF = F[F.set == "A_ETKB_direct"]
F_ZERO = dict(zip(fF[fF.yil.isna()].epias_kaynak, fF[fF.yil.isna()].deger_kgCO2e_per_MWh))
EF_A = {}
for e in ETKB_YEARS:
    g = fF[fF.yil == e]; EF_A[e] = dict(F_ZERO); EF_A[e].update(dict(zip(g.epias_kaynak, g.deger_kgCO2e_per_MWh)))
# AR5 alt/ust bantlari (Set B ve C icin)
BAND = {}
for s in ["B_fuel_direct", "C_AR5_lifecycle"]:
    g = F[F.set == s].set_index("epias_kaynak")
    BAND[s] = (g.alt.fillna(g.deger_kgCO2e_per_MWh).to_dict(), g.ust.fillna(g.deger_kgCO2e_per_MWh).to_dict())


def ci(d, ef):
    num = sum(d[c] * ef.get(c, 0.0) for c in SOURCES)
    return num / d.gen_sum.replace(0, np.nan), num   # kg CO2/MWh, kg CO2/h


def ci_yearly(d, efy, scale=None):
    """Yila ozgu faktor sozlugu efy[yil][kaynak]; scale[yil][kaynak] istege bagli carpan (brut/net duzeltmesi)."""
    yv = d.ts.dt.year.values
    num = 0.0
    for c in SOURCES:
        ef_c = np.array([efy[nearest_year(y)].get(c, 0.0) * (scale.get(y, {}).get(c, 1.0) if scale else 1.0) for y in yv])
        num = num + d[c].values * ef_c
    num = pd.Series(num, index=d.index)
    return num / d.gen_sum.replace(0, np.nan), num


for s, ef in SETS.items():
    rt[f"CI_{s}"], rt[f"E_{s}"] = ci(rt, ef)
for s, (lo, hi) in BAND.items():
    rt[f"CI_{s}_min"], _ = ci(rt, lo); rt[f"CI_{s}_max"], _ = ci(rt, hi)
rt["CI_A_ETKB_direct"], rt["E_A_ETKB_direct"] = ci_yearly(rt, EF_A)
for e in ETKB_YEARS:                                     # faktor yili duyarliligi: tek bir formun faktorleri tum yillara uygulanir
    rt[f"CI_A_fixed{e}"], _ = ci(rt, EF_A[e])
rt["CI_A_fixed_min"] = rt[[f"CI_A_fixed{e}" for e in ETKB_YEARS]].min(axis=1); rt["CI_A_fixed_max"] = rt[[f"CI_A_fixed{e}" for e in ETKB_YEARS]].max(axis=1)
# Seri kurgusu duyarliligi: Set A faktorleri tam UEVM ve tam gercek zamanli seriye de uygulanir
UEVM_DF["CI"], UEVM_DF["E"] = ci_yearly(UEVM_DF, EF_A); RTG["CI"], RTG["E"] = ci_yearly(RTG, EF_A)
UEVM_DF["year"] = UEVM_DF.ts.dt.year; RTG["year"] = RTG.ts.dt.year
rt["CI"] = rt["CI_A_ETKB_direct"]            # birincil gosterge: dogrudan, ETKB yakit bazli, yila ozgu
rt["CI_lc"] = rt["CI_C_AR5_lifecycle"]      # ikincil: yasam dongusu
rt["ren_share"] = rt[REN].sum(axis=1) / rt.gen_sum
rt["vre_share"] = rt[VRE].sum(axis=1) / rt.gen_sum
rt["hydro_share"] = (rt.dammedHydro + rt.river) / rt.gen_sum
rt["fossil_share"] = rt[FOSSIL].sum(axis=1) / rt.gen_sum
rt["gas_share"] = (rt.naturalGas + rt.lng) / rt.gen_sum
rt["coal_share"] = (rt.lignite + rt.asphaltiteCoal + rt.importCoal + rt.blackCoal) / rt.gen_sum
rt["year"] = rt.ts.dt.year; rt["month"] = rt.ts.dt.month; rt["hour"] = rt.ts.dt.hour; rt["dow"] = rt.ts.dt.dayofweek
rt["season"] = rt.month.map({12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"})
rt["weekend"] = rt.dow >= 5
keep = ["ts", "year", "month", "hour", "dow", "season", "weekend", "total", "gen_sum", "importExport"] + SOURCES + \
       [c for c in rt.columns if c.startswith("CI") or c.startswith("E_")] + ["ren_share", "vre_share", "hydro_share", "fossil_share", "gas_share", "coal_share"]
rt[keep].to_csv(os.path.join(OUT, "saatlik_karbon_yogunlugu.csv"), index=False)


def wmean(v, w):
    v, w = np.asarray(v, float), np.asarray(w, float); ok = ~np.isnan(v) & (w > 0)
    return float(np.average(v[ok], weights=w[ok])) if ok.any() else np.nan


A_UEVM = {int(y): wmean(g.CI, g.gen_sum) for y, g in UEVM_DF.groupby("year")}
A_RTG = {int(y): wmean(g.CI, g.gen_sum) for y, g in RTG.groupby("year")}
GEN_UEVM = {int(y): g.gen_sum.sum() / 1e6 for y, g in UEVM_DF.groupby("year")}; GEN_RTG = {int(y): g.gen_sum.sum() / 1e6 for y, g in RTG.groupby("year")}

# ---- T1 yillik ozet (tam yillar + 2026 kismi ayri)
rows = []
for y, g in rt.groupby("year"):
    r = dict(year=y, hours=len(g), generation_TWh=g.gen_sum.sum() / 1e6, net_import_TWh=g.importExport.sum() / 1e6,
             CI_direct_gw=wmean(g.CI, g.gen_sum), CI_direct_mean=g.CI.mean(), CI_direct_sd=g.CI.std(), CI_direct_cv=g.CI.std() / g.CI.mean(),
             CI_direct_p5=g.CI.quantile(.05), CI_direct_p50=g.CI.quantile(.5), CI_direct_p95=g.CI.quantile(.95), CI_direct_min=g.CI.min(), CI_direct_max=g.CI.max(),
             CI_lc_gw=wmean(g.CI_lc, g.gen_sum), CI_lc_sd=g.CI_lc.std(), CI_lc_p5=g.CI_lc.quantile(.05), CI_lc_p95=g.CI_lc.quantile(.95),
             CI_B_gw=wmean(g.CI_B_fuel_direct, g.gen_sum), CI_D_gw=wmean(g.CI_D_SahinEsen_lifecycle, g.gen_sum),
             CI_B_min_gw=wmean(g.CI_B_fuel_direct_min, g.gen_sum), CI_B_max_gw=wmean(g.CI_B_fuel_direct_max, g.gen_sum),
             CI_C_min_gw=wmean(g.CI_C_AR5_lifecycle_min, g.gen_sum), CI_C_max_gw=wmean(g.CI_C_AR5_lifecycle_max, g.gen_sum),
             CI_A_fixed_min_gw=wmean(g.CI_A_fixed_min, g.gen_sum), CI_A_fixed_max_gw=wmean(g.CI_A_fixed_max, g.gen_sum), CI_A_uevm_gw=A_UEVM.get(int(y)), CI_A_rtg_gw=A_RTG.get(int(y)), generation_uevm_TWh=GEN_UEVM.get(int(y)), generation_rtg_TWh=GEN_RTG.get(int(y)),
             **{f"CI_A_fixed{e}_gw": wmean(g[f"CI_A_fixed{e}"], g.gen_sum) for e in ETKB_YEARS}, etkb_factor_year=nearest_year(y),
             emissions_direct_Mt=g.E_A_ETKB_direct.sum() / 1e9, emissions_direct_B_Mt=g.E_B_fuel_direct.sum() / 1e9, emissions_lc_Mt=g.E_C_AR5_lifecycle.sum() / 1e9,
             ren_share=g[REN].sum().sum() / g.gen_sum.sum(), vre_share=g[VRE].sum().sum() / g.gen_sum.sum(), hydro_share=(g.dammedHydro.sum() + g.river.sum()) / g.gen_sum.sum(),
             gas_share=(g.naturalGas.sum() + g.lng.sum()) / g.gen_sum.sum(), coal_share=(g.lignite.sum() + g.asphaltiteCoal.sum() + g.importCoal.sum() + g.blackCoal.sum()) / g.gen_sum.sum(),
             geothermal_share=g.geothermal.sum() / g.gen_sum.sum(), hours_below_200=(g.CI < 200).mean(), hours_above_500=(g.CI > 500).mean())
    rows.append(r)
T1 = pd.DataFrame(rows); T1.to_csv(os.path.join(OUT, "T1_yillik_ozet.csv"), index=False)

# ---- T2 kaynak paylari ve emisyon katkilari (yillik, Set A ve C)
rows = []
for y, g in rt[rt.year.isin(YEARS_FULL)].groupby("year"):
    tot_gen = g.gen_sum.sum(); EB, EC = EF_A[nearest_year(y)], SETS["C_AR5_lifecycle"]
    tot_eB = sum(g[c].sum() * EB.get(c, 0) for c in SOURCES); tot_eC = sum(g[c].sum() * EC.get(c, 0) for c in SOURCES)
    for c in SOURCES:
        rows.append(dict(year=y, source=c, category=CAT[c], generation_TWh=g[c].sum() / 1e6, gen_share=g[c].sum() / tot_gen,
                         emis_share_direct=g[c].sum() * EB.get(c, 0) / tot_eB, emis_share_lc=g[c].sum() * EC.get(c, 0) / tot_eC,
                         emissions_direct_Mt=g[c].sum() * EB.get(c, 0) / 1e9))
T2 = pd.DataFrame(rows); T2.to_csv(os.path.join(OUT, "T2_kaynak_katkilari.csv"), index=False)

# ---- T3 gun ici profil (saat x mevsim), T4 aylik, T5 hafta ici/sonu
prof = rt[rt.year.isin(YEARS_FULL)].groupby(["season", "hour"]).apply(lambda g: pd.Series(dict(CI_mean=g.CI.mean(), CI_lc_mean=g.CI_lc.mean(), CI_p10=g.CI.quantile(.1), CI_p90=g.CI.quantile(.9), gen_mean_MW=g.gen_sum.mean(), vre_share=g[VRE].sum().sum() / g.gen_sum.sum()))).reset_index()
prof.to_csv(os.path.join(OUT, "T3_gun_ici_profil_mevsim.csv"), index=False)
prof_y = rt.groupby(["year", "hour"]).apply(lambda g: pd.Series(dict(CI_mean=g.CI.mean(), CI_lc_mean=g.CI_lc.mean(), sun_share=g.sun.sum() / g.gen_sum.sum()))).reset_index()
prof_y.to_csv(os.path.join(OUT, "T3b_gun_ici_profil_yil.csv"), index=False)
mon = rt.groupby(["year", "month"]).apply(lambda g: pd.Series(dict(CI_gw=wmean(g.CI, g.gen_sum), CI_lc_gw=wmean(g.CI_lc, g.gen_sum), CI_sd=g.CI.std(), generation_TWh=g.gen_sum.sum() / 1e6,
                                                                   hydro_share=(g.dammedHydro.sum() + g.river.sum()) / g.gen_sum.sum(), vre_share=g[VRE].sum().sum() / g.gen_sum.sum(),
                                                                   gas_share=(g.naturalGas.sum() + g.lng.sum()) / g.gen_sum.sum(), coal_share=(g.lignite.sum() + g.asphaltiteCoal.sum() + g.importCoal.sum() + g.blackCoal.sum()) / g.gen_sum.sum()))).reset_index()
mon.to_csv(os.path.join(OUT, "T4_aylik.csv"), index=False)
wk = rt[rt.year.isin(YEARS_FULL)].groupby(["weekend", "hour"]).CI.mean().unstack(0); wk.columns = ["weekday", "weekend"]
wk.to_csv(os.path.join(OUT, "T5_haftaici_haftasonu.csv"))
hm = rt[rt.year.isin(YEARS_FULL)].groupby(["month", "hour"]).CI.mean().unstack(1); hm.to_csv(os.path.join(OUT, "T3c_isi_haritasi_ay_saat.csv"))

# ---- T6 CI ile uretim karmasi iliskisi (saatlik; yil sabit etkili EKK, yalnizca tanimlayici)
NW_LAG = 168   # Newey-West gecikmesi: bir hafta (gunluk ve haftalik dongu), Newey ve West (1987)
NW_LAGS_SENS = (336, 720)   # duyarlilik: iki hafta ve otuz gun (Revizyon 2, H2-2)


def ols(y, X):
    """EKK; HC1 ve Newey-West (Bartlett agirlikli; NW_LAG ve NW_LAGS_SENS gecikmeleri) standart hatalari, R2 ve artiklarin
    birinci derece otokorelasyonu. Gozlemler zaman sirasinda olmalidir."""
    X = np.column_stack([np.ones(len(y))] + X); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    n, k = X.shape; XtX = np.linalg.pinv(X.T @ X); u = X * e[:, None]; S0 = u.T @ u
    V = XtX @ S0 @ XtX * n / (n - k)
    se_nw = {}
    for L in (NW_LAG,) + NW_LAGS_SENS:
        S = S0.copy()
        for l in range(1, L + 1):
            G = u[l:].T @ u[:-l]; S = S + (1 - l / (L + 1)) * (G + G.T)
        se_nw[L] = np.sqrt(np.diag(XtX @ S @ XtX * n / (n - k)))
    ac = {k: float(np.corrcoef(e[k:], e[:-k])[0, 1]) for k in (1, 24, 168)}   # artik otokorelasyonu (Revizyon 2, H2-2 gecikme gerekcesi)
    return (b, np.sqrt(np.diag(V)), 1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum(), se_nw, ac)


g = rt[rt.year.isin(YEARS_FULL)].dropna(subset=["CI"]).sort_values("ts")
yd = pd.get_dummies(g.year, drop_first=True).astype(float).values
rows = []
for xs, lab in [(["ren_share"], "renewable share"), (["vre_share"], "wind+solar share"), (["hydro_share"], "hydro share"), (["vre_share", "hydro_share"], "wind+solar + hydro"),
                (["gas_share"], "gas share"), (["coal_share"], "coal share")]:
    b, se, r2, se_nw, ac1 = ols(g.CI.values, [g[x].values for x in xs] + [yd[:, i] for i in range(yd.shape[1])])
    rows.append(dict(regressors=lab, n=len(g), r2=r2, resid_ac1=ac1[1], resid_ac24=ac1[24], resid_ac168=ac1[168], **{f"b_{x}_per_pp": b[i + 1] / 100 for i, x in enumerate(xs)},
                     **{f"se_{x}_per_pp": se[i + 1] / 100 for i, x in enumerate(xs)},
                     **{f"se_nw{L}_{x}_per_pp": se_nw[L][i + 1] / 100 for L in (NW_LAG,) + NW_LAGS_SENS for i, x in enumerate(xs)}))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "T6_karma_iliskisi.csv"), index=False)
# binned: yenilenebilir payi dilimlerine gore CI
g = g.copy(); g["ren_bin"] = pd.cut(g.ren_share, np.arange(0, 1.01, 0.1))
g.groupby("ren_bin", observed=True).agg(hours=("CI", "size"), CI_mean=("CI", "mean"), CI_p10=("CI", lambda x: x.quantile(.1)), CI_p90=("CI", lambda x: x.quantile(.9))).reset_index().to_csv(os.path.join(OUT, "T6b_yenilenebilir_dilim.csv"), index=False)

# ---- T7 degiskenlik: saatlik rampa, gunluk aralik, ekstremler
rt["dCI"] = rt.CI.diff()
daily = rt.groupby(rt.ts.dt.date).agg(CI_min=("CI", "min"), CI_max=("CI", "max"), CI_mean=("CI", "mean"), year=("year", "first"))
daily["range"] = daily.CI_max - daily.CI_min
var_rows = []
for y, gy in rt.groupby("year"):
    d = daily[daily.year == y]
    var_rows.append(dict(year=y, ramp_abs_mean=gy.dCI.abs().mean(), ramp_p95=gy.dCI.abs().quantile(.95), ramp_max=gy.dCI.abs().max(),
                         daily_range_mean=d.range.mean(), daily_range_p90=d.range.quantile(.9), daily_range_max=d.range.max(),
                         share_days_range_gt_100=(d.range > 100).mean(), share_days_range_gt_200=(d.range > 200).mean()))
pd.DataFrame(var_rows).to_csv(os.path.join(OUT, "T7_degiskenlik.csv"), index=False)
daily.reset_index().rename(columns={"ts": "date"}).to_csv(os.path.join(OUT, "T7b_gunluk.csv"), index=False)
ext = rt[rt.year.isin(YEARS_FULL)].copy()
lo = ext[ext.CI <= ext.CI.quantile(.01)]; hi = ext[ext.CI >= ext.CI.quantile(.99)]
comp = pd.DataFrame({"lowest_1pct": lo[SOURCES].sum() / lo.gen_sum.sum(), "highest_1pct": hi[SOURCES].sum() / hi.gen_sum.sum(), "all_hours": ext[SOURCES].sum() / ext.gen_sum.sum()})
comp.loc["CI_mean"] = [lo.CI.mean(), hi.CI.mean(), ext.CI.mean()]; comp.loc["gen_mean_MW"] = [lo.gen_sum.mean(), hi.gen_sum.mean(), ext.gen_sum.mean()]
comp.loc["n_hours"] = [len(lo), len(hi), len(ext)]
comp.to_csv(os.path.join(OUT, "T8_ekstrem_saatler.csv"))
hours_lo = lo.groupby("hour").size().reindex(range(24), fill_value=0); hours_hi = hi.groupby("hour").size().reindex(range(24), fill_value=0)
mon_lo = lo.groupby("month").size().reindex(range(1, 13), fill_value=0); mon_hi = hi.groupby("month").size().reindex(range(1, 13), fill_value=0)
pd.DataFrame({"low_by_hour": hours_lo, "high_by_hour": hours_hi}).to_csv(os.path.join(OUT, "T8b_ekstrem_saat_dagilimi.csv"))
pd.DataFrame({"low_by_month": mon_lo, "high_by_month": mon_hi}).to_csv(os.path.join(OUT, "T8c_ekstrem_ay_dagilimi.csv"))

# ---- T9 dogrulama: Ember yillik ve aylik (yasam dongusu, uretim bazli) ile karsilastirma
emb_y = pd.read_csv(os.path.join(VERI, "ember", "ember_turkiye_2008_2025.csv"))
emb_y = emb_y[emb_y["Electricity source"] == "Total generation"][["Year", "Generation (TWh)", "Emissions intensity (gCO2e/kWh)"]].rename(columns={"Year": "year", "Generation (TWh)": "ember_gen_TWh", "Emissions intensity (gCO2e/kWh)": "ember_CI_lc"})
val = T1[["year", "generation_TWh", "CI_lc_gw", "CI_direct_gw", "CI_D_gw"]].merge(emb_y, on="year", how="left")
val["diff_lc_minus_ember"] = val.CI_lc_gw - val.ember_CI_lc; val["gen_ratio_epias_over_ember"] = val.generation_TWh / val.ember_gen_TWh
val["CI_direct_lower_bound_if_gap_zero_emission"] = val.CI_direct_gw * val.gen_ratio_epias_over_ember   # eksik (lisanssiz) uretim sifir emisyonlu varsayilirsa
val["CI_lc_lower_bound_if_gap_solar"] = (val.CI_lc_gw * val.generation_TWh + 48.0 * (val.ember_gen_TWh - val.generation_TWh)) / val.ember_gen_TWh   # eksik uretim gunes (AR5 48) varsayilirsa
val.to_csv(os.path.join(OUT, "T9_dogrulama_ember_yillik.csv"), index=False)
emb_m = pd.read_csv(os.path.join(VERI, "ember", "ember_turkiye_aylik.csv"))
emb_m = emb_m[emb_m["Electricity source"] == "Total generation"][["Date", "Generation (TWh)", "Emissions intensity (gCO2e/kWh)"]]
emb_m["year"] = pd.to_datetime(emb_m.Date).dt.year; emb_m["month"] = pd.to_datetime(emb_m.Date).dt.month
emb_m = emb_m[emb_m.year.isin(YEARS_FULL)]
vm = mon.merge(emb_m.rename(columns={"Generation (TWh)": "ember_gen_TWh", "Emissions intensity (gCO2e/kWh)": "ember_CI_lc"}), on=["year", "month"], how="inner")
vm["diff"] = vm.CI_lc_gw - vm.ember_CI_lc
vm.to_csv(os.path.join(OUT, "T9b_dogrulama_ember_aylik.csv"), index=False)
corr = float(np.corrcoef(vm.CI_lc_gw, vm.ember_CI_lc)[0, 1]) if len(vm) > 2 else np.nan
pd.DataFrame([dict(n_months=len(vm), pearson_r=corr, mean_diff=vm["diff"].mean(), mean_abs_diff=vm["diff"].abs().mean(), rmse=np.sqrt((vm["diff"] ** 2).mean()))]).to_csv(os.path.join(OUT, "T9c_dogrulama_ozet.csv"), index=False)

# ---- Hakem 3 ek analizleri (revizyon 1)
_wm = lambda x, w: float((x * w).sum() / w.sum())
_yrs = rt[rt.year.isin(YEARS_FULL)]
# T0d termik kaynaklarda gercek zamanli / UEVM uretim orani, yakit ve yil bazinda (ETKB 2020 net/brut faktor orani ile karsilastirma icin)
_net = pd.read_csv(os.path.join(VERI, "faktorler", "etkb_net_2020.csv"))
EF_NET20 = dict(zip(_net[_net.tur == "yakit"].epias_kaynak, _net[_net.tur == "yakit"].deger_kgCO2_per_MWh.astype(float)))
_r0d = []
for y in YEARS_FULL:
    a, b = RTG[RTG.year == y], UEVM_DF[UEVM_DF.year == y]
    for k in THERMAL + ["thermal_total"]:
        ga = (a[THERMAL].sum().sum() if k == "thermal_total" else a[k].sum()) / 1e6
        gb = (b[THERMAL].sum().sum() if k == "thermal_total" else b[k].sum()) / 1e6
        _r0d.append(dict(year=y, source=k, rt_TWh=ga, uevm_TWh=gb, ratio_rt_over_uevm=ga / gb if gb > 0 else np.nan,
                         etkb2020_net_over_gross=(EF_NET20[k] / EF_A[2020][k]) if k in EF_NET20 else np.nan))
pd.DataFrame(_r0d).to_csv(os.path.join(OUT, "T0d_termik_seri_orani.csv"), index=False)

# T12 net taban, 2020: tum kaynaklar UEVM (net) x ETKB 2020 net bazli faktorler; karsilastirma: birincil (hibrit, brut) seri
_EFn = {k: 0.0 for k in SOURCES}; _EFn.update(EF_NET20)
_u = UEVM_DF[UEVM_DF.year == 2020].set_index("ts"); _u_ci, _ = ci(_u, _EFn)
_h = rt[rt.year == 2020].set_index("ts")
_pn = _u_ci.groupby(_u_ci.index.hour).mean(); _ph = _h.CI.groupby(_h.index.hour).mean()
_natn = float(_net[(_net.tur == "ulusal") & (_net.ad == "uretim")].deger_kgCO2_per_MWh.iloc[0])
pd.DataFrame([dict(year=2020, CI_net_gw=_wm(_u_ci, _u.gen_sum), CI_hybrid_gw=_wm(_h.CI, _h.gen_sum), etkb_national_net=_natn,
                   etkb_national_gross=1000 * float(pd.read_csv(os.path.join(VERI, "faktorler", "etkb_ulusal_faktorler.csv")).set_index("yil").loc[2020, "uretim_CO2"]),
                   r_hourly=float(_u_ci.corr(_h.CI.reindex(_u_ci.index))), peak_hour_net=int(_pn.idxmax()), peak_hour_hybrid=int(_ph.idxmax()),
                   min_hour_net=int(_pn.idxmin()), min_hour_hybrid=int(_ph.idxmin()), amplitude_net=float(_pn.max() - _pn.min()),
                   amplitude_hybrid=float(_ph.max() - _ph.min()))]).to_csv(os.path.join(OUT, "T12_net_taban_2020.csv"), index=False)

# T13 sabit faktorlu seri: 2023 ETKB faktorleri tum yillara (karsi-olgusal; birincil seri yila ozgu faktorlerle kalir)
_r13 = []
for y in YEARS_FULL:
    d = _yrs[_yrs.year == y]
    py = d.groupby("hour").CI.mean(); pf = d.groupby("hour").CI_A_fixed2023.mean()
    _r13.append(dict(year=y, CI_yearly_factors_gw=_wm(d.CI, d.gen_sum), CI_fixed2023_gw=_wm(d.CI_A_fixed2023, d.gen_sum),
                     amplitude_yearly=float(py.max() - py.min()), amplitude_fixed2023=float(pf.max() - pf.min()),
                     h13_yearly=float(py[13]), h13_fixed2023=float(pf[13]), h05_yearly=float(py[5]), h05_fixed2023=float(pf[5]),
                     gas_factor=EF_A[nearest_year(y)]["naturalGas"],
                     gas_gross_eff_implied=56100 * 3.6 / 1000 / EF_A[nearest_year(y)]["naturalGas"]))   # IPCC 2006 Tablo 2.2 dogal gaz 56 100 kg CO2/TJ
pd.DataFrame(_r13).to_csv(os.path.join(OUT, "T13_sabit_faktor.csv"), index=False)

# T14 B seti net taban: tum kaynaklar UEVM (net) x B; karsilastirma: B seti birincil (hibrit, brut termik) seri.
# Revizyon 2 (H3-1): ayni faktor setiyle iki tabanin ortalama gunluk profil genligi, en yuksek/en dusuk saat ve saatlik korelasyon
_r14 = []
for y in YEARS_FULL:
    d = UEVM_DF[UEVM_DF.year == y].set_index("ts"); c, _ = ci(d, SETS["B_fuel_direct"])
    h = _yrs[_yrs.year == y].set_index("ts"); ch, _ = ci(h, SETS["B_fuel_direct"])
    pn = c.groupby(c.index.hour).mean(); ph = ch.groupby(ch.index.hour).mean()
    _r14.append(dict(year=y, CI_B_net_uevm_gw=_wm(c, d.gen_sum), CI_B_hybrid_gw=_wm(ch, h.gen_sum),
                     amplitude_B_net=float(pn.max() - pn.min()), amplitude_B_hybrid=float(ph.max() - ph.min()),
                     peak_hour_net=int(pn.idxmax()), peak_hour_hybrid=int(ph.idxmax()), min_hour_net=int(pn.idxmin()),
                     min_hour_hybrid=int(ph.idxmin()), r_hourly=float(c.corr(ch.reindex(c.index)))))
pd.DataFrame(_r14).to_csv(os.path.join(OUT, "T14_B_net_taban.csv"), index=False)

# T15 jeotermal payi ve duyarlilik: artis = pay x faktor (Akin vd. 2020: 2019 olcumu 582.16 g/kWh guce gore agirlikli; 2024 model tahmini 103.0 g/kWh)
_r15 = []
for y in YEARS_FULL:
    d = _yrs[_yrs.year == y]; sh = d.geothermal.sum() / d.gen_sum.sum()
    _r15.append(dict(year=y, geothermal_share=sh, increase_per_100g=sh * 100, increase_at_582=sh * 582.16, increase_at_103=sh * 103.0))
pd.DataFrame(_r15).to_csv(os.path.join(OUT, "T15_jeotermal.csv"), index=False)

# ---- T9d Ember farkinin kaynak faktorlerine gore ayristirilmasi (C setinden Ember faktorlerine ardisik ikame)
embs = pd.read_csv(os.path.join(VERI, "ember", "ember_turkiye_2008_2025.csv"))
eint = lambda src, y: float(embs[(embs["Electricity source"] == src) & (embs.Year == y)]["Emissions intensity (gCO2e/kWh)"].iloc[0])
fcsv = pd.read_csv(os.path.join(VERI, "faktorler", "emisyon_faktorleri.csv"))
FC = dict(zip(fcsv[fcsv.set == "C_AR5_lifecycle"].epias_kaynak, fcsv[fcsv.set == "C_AR5_lifecycle"].deger_kgCO2e_per_MWh.astype(float)))
GY = rt.groupby("year")[SOURCES].sum()
steps = [("lignite", ["lignite", "asphaltiteCoal"], "Coal"), ("hard_coal", ["importCoal", "blackCoal"], "Coal"),
         ("gas", ["naturalGas", "lng"], "Gas"), ("wind", ["wind"], "Wind")]
rows9d = []
for y in YEARS_FULL:
    g = GY.loc[y]; tot = g.sum()
    base = sum(g[k] * FC[k] for k in SOURCES) / tot
    r = dict(year=y, CI_C=base, CI_ember=eint("Total generation", y), ember_coal=eint("Coal", y), ember_gas=eint("Gas", y))
    r["gap_ember_minus_C"] = r["CI_ember"] - base
    cum = base
    for name, srcs, esrc in steps:
        d = sum(g[k] * (eint(esrc, y) - FC[k]) for k in srcs) / tot
        r["d_" + name] = d; cum += d
        r["share_" + name] = sum(g[k] for k in srcs) / tot
    r["CI_C_with_ember_factors"] = cum
    r["d_mix_and_coverage"] = r["CI_ember"] - cum
    rows9d.append(r)
T9d = pd.DataFrame(rows9d); T9d.to_csv(os.path.join(OUT, "T9d_ember_fark_ayristirma.csv"), index=False)

# ---- T10 seri kurgusu: hibrit (birincil) / tam UEVM / tam gercek zamanli
m = rt[["ts", "CI", "gen_sum"]].merge(UEVM_DF[["ts", "CI", "gen_sum"]].rename(columns={"CI": "CI_uevm", "gen_sum": "gen_uevm"}), on="ts") \
    .merge(RTG[["ts", "CI", "gen_sum"]].rename(columns={"CI": "CI_rtg", "gen_sum": "gen_rtg"}), on="ts")
m["year"] = m.ts.dt.year
cmp = m.groupby("year").apply(lambda g: pd.Series(dict(hours=len(g), gen_hybrid_TWh=g.gen_sum.sum() / 1e6, gen_uevm_TWh=g.gen_uevm.sum() / 1e6, gen_rtg_TWh=g.gen_rtg.sum() / 1e6,
                                                        CI_hybrid_gw=wmean(g.CI, g.gen_sum), CI_uevm_gw=wmean(g.CI_uevm, g.gen_uevm), CI_rtg_gw=wmean(g.CI_rtg, g.gen_rtg),
                                                        r_hybrid_uevm=np.corrcoef(g.CI.fillna(0), g.CI_uevm.fillna(0))[0, 1], r_hybrid_rtg=np.corrcoef(g.CI.fillna(0), g.CI_rtg.fillna(0))[0, 1],
                                                        mad_hybrid_uevm=(g.CI - g.CI_uevm).abs().mean(), mad_hybrid_rtg=(g.CI - g.CI_rtg).abs().mean()))).reset_index()
cmp.to_csv(os.path.join(OUT, "T10_seri_kurgusu.csv"), index=False)

# ---- T11 dogrulama: ETKB ulusal uretim emisyon faktoru (brut uretim bazli)
nat = pd.read_csv(os.path.join(VERI, "faktorler", "etkb_ulusal_faktorler.csv"))
rows = []
for _, n in nat.iterrows():
    g = rt[rt.year == n.yil]
    r = dict(year=int(n.yil), etkb_basis=n.baz, etkb_form=n.form, etkb_national_CO2=n.uretim_CO2 * 1000, etkb_national_CO2e=n.uretim_CO2e * 1000,
             etkb_transmission_CO2=n.iletim_CO2 * 1000, etkb_distribution_CO2=n.dagitim_CO2 * 1000,
             this_study_A_hybrid_gw=wmean(g.CI_A_ETKB_direct, g.gen_sum), this_study_A_uevm_gw=A_UEVM.get(int(n.yil)), this_study_A_rtg_gw=A_RTG.get(int(n.yil)),
             this_study_B_ipcc_gw=wmean(g.CI_B_fuel_direct, g.gen_sum))
    for k in ["hybrid", "uevm", "rtg"]:
        r[f"diff_A_{k}_minus_etkb"] = r[f"this_study_A_{k}_gw"] - r["etkb_national_CO2"]
    rows.append(r)
T11 = pd.DataFrame(rows); T11.to_csv(os.path.join(OUT, "T11_dogrulama_etkb.csv"), index=False)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
print(pd.DataFrame([dq]).T); print(T1.round(3).T.to_string()); print(pd.read_csv(os.path.join(OUT, "T6_karma_iliskisi.csv")).round(3)); print(pd.DataFrame(var_rows).round(1)); print(val.round(1)); print(pd.read_csv(os.path.join(OUT, "T9c_dogrulama_ozet.csv")).round(3))
print(comp.round(3)); print(T11.round(1).T.to_string()); print(T9d.round(2).T.to_string())
