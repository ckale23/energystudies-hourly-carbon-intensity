"""ETKB-EVCED FRM-042 'Turkiye Elektrik Uretimi ve Elektrik Tuketim Noktasi Emisyon Faktorleri Bilgi Formu' degerleri.
Kaynak PDF'ler: ../faktorler/etkb/ (ETKB sayfasi: enerji.gov.tr/evced-cevre-ve-iklim-elektrik-uretim-tuketim-emisyon-faktorleri; yalnizca 2020-2023 yayimlanmistir)
Her formun 2. sayfasindaki 'Elektrik Santralleri icin Yakitlara Gore Elektrik Uretim Emisyon Faktorleri' tablosu (tCO2/MWh, tCO2-es/MWh) transkribe edilmistir.
Rev.01 formlari (2020 yeniden hesap, 2021, 2022, 2023): 'birim brut elektrik uretimi basina'. (Rev.00 2020 formu net bazlidir; kullanilmaz.)
Cikti: ../faktorler/emisyon_faktorleri.csv (Set A satirlari eklenir), ../faktorler/etkb_ulusal_faktorler.csv
"""
import os
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); FK = os.path.join(HERE, "..", "faktorler")
FORM = {  # yil: (dosya, hesaplama yayim tarihi, rev, baz)
    2020: ("ETKB_2020_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf", "18.03.2024", "FRM-042 Rev.01, hesaplama rev.01", "brut"),
    2021: ("ETKB_2021_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf", "18.03.2024", "FRM-042 Rev.01, hesaplama rev.00", "brut"),
    2022: ("ETKB_2022_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf", "06.12.2024", "FRM-042 Rev.01, hesaplama rev.00", "brut"),
    2023: ("ETKB_2023_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf", "26.12.2025", "FRM-042 Rev.01, hesaplama rev.00", "brut"),
}
# yakit sirasi: Linyit, Tas Komuru, Asfaltit, Ithal Komur, Dogalgaz, Fuel Oil, Motorin ; (CO2, CO2e) tCO2/MWh
FUEL = {
    2020: [(1.115, 1.120), (1.008, 1.013), (1.000, 1.005), (0.811, 0.815), (0.363, 0.369), (0.595, 0.596), (0.634, 0.636)],
    2021: [(1.152, 1.165), (0.994, 0.998), (0.953, 0.958), (0.806, 0.810), (0.374, 0.380), (0.785, 0.786), (0.581, 0.582)],
    2022: [(1.177, 1.188), (1.007, 1.011), (1.019, 1.024), (0.816, 0.820), (0.374, 0.379), (1.310, 1.312), (0.947, 0.948)],
    2023: [(1.122, 1.133), (1.045, 1.050), (1.078, 1.083), (0.800, 0.803), (0.400, 0.405), (1.240, 1.241), (0.862, 0.863)],
}
# ulusal (uretim) ve tuketim noktasi faktorleri: (CO2, CO2e) x (uretim, iletim, dagitim)
NAT = {2020: [(0.417, 0.420), (0.424, 0.427), (0.459, 0.462)], 2021: [(0.434, 0.439), (0.440, 0.445), (0.475, 0.479)],
       2022: [(0.438, 0.442), (0.442, 0.445), (0.474, 0.478)], 2023: [(0.430, 0.434), (0.433, 0.436), (0.465, 0.469)]}
# ETKB yakit adi -> EPIAS kaynak kodlari
MAP = [("Linyit", ["lignite"], "lignite"), ("Tas Komuru", ["blackCoal"], "hardcoal"), ("Asfaltit", ["asphaltiteCoal"], "lignite"),
       ("Ithal Komur", ["importCoal"], "hardcoal"), ("Dogalgaz", ["naturalGas", "lng"], "gas"), ("Fuel Oil", ["fueloil"], "oil"), ("Motorin", ["naphta"], "oil")]
ZERO = [("biomass", "biomass", "ETKB formunda yakit faktoru yok; biyojenik CO2 enerji sektorunde sayilmaz (IPCC 2006)"),
        ("wasteheat", "other", "ETKB formunda faktor yok; ek yakit olmadigi varsayildi [KAYNAK GEREKLI]"),
        ("geothermal", "geothermal", "ETKB formunda faktor yok; Set F'de Akin vd. 2020 degeri uygulanir"),
        ("dammedHydro", "hydro", ""), ("river", "hydro", ""), ("wind", "wind", ""), ("sun", "solar", "")]

rows = []
for y, vals in FUEL.items():
    f, tarih, rev, baz = FORM[y]
    for (ad, codes, kat), (co2, co2e) in zip(MAP, vals):
        for c in codes:
            rows.append(dict(set="A_ETKB_direct", yil=y, epias_kaynak=c, kategori=kat, deger_kgCO2e_per_MWh=round(co2 * 1000), deger_CO2e_kg_per_MWh=round(co2e * 1000),
                             alt="", ust="", sistem_siniri="direct", kaynak=f"ETKB-EVCED {rev}; hesaplama donemi {y}, yayim {tarih}",
                             kaynak_konum=f"{f}, s.2, 'Yakitlara Gore Elektrik Uretim Emisyon Faktorleri', satir '{ad}'",
                             **{"not": f"tCO2/MWh brut uretim; CO2 degeri birincil, CO2-es ayri sutunda" + (" ; LNG dogalgaz faktoru" if c == "lng" else "") + (" ; motorin faktoru nafta icin uygulandi" if c == "naphta" else "")}))
for c, kat, nt in ZERO:
    rows.append(dict(set="A_ETKB_direct", yil="", epias_kaynak=c, kategori=kat, deger_kgCO2e_per_MWh=0, deger_CO2e_kg_per_MWh=0, alt="", ust="", sistem_siniri="direct",
                     kaynak="Dogrudan yanma emisyonu yok (IPCC AR5 Ek III Tablo A.III.2 konvansiyonu)", kaynak_konum="-", **{"not": nt}))
F = pd.read_csv(os.path.join(FK, "emisyon_faktorleri.csv"))
F = F[F.set != "A_ETKB_direct"]
if "yil" not in F.columns: F.insert(1, "yil", "")
if "deger_CO2e_kg_per_MWh" not in F.columns: F.insert(F.columns.get_loc("deger_kgCO2e_per_MWh") + 1, "deger_CO2e_kg_per_MWh", "")
F = pd.concat([F, pd.DataFrame(rows)[F.columns]], ignore_index=True)
F.to_csv(os.path.join(FK, "emisyon_faktorleri.csv"), index=False)

nat = []
for y, v in NAT.items():
    f, tarih, rev, baz = FORM[y]
    nat.append(dict(yil=y, baz=baz, form=rev, yayim=tarih, dosya=f, uretim_CO2=v[0][0], uretim_CO2e=v[0][1], iletim_CO2=v[1][0], iletim_CO2e=v[1][1], dagitim_CO2=v[2][0], dagitim_CO2e=v[2][1]))
pd.DataFrame(nat).to_csv(os.path.join(FK, "etkb_ulusal_faktorler.csv"), index=False)
print(F.set.value_counts()); print(pd.DataFrame(nat))
