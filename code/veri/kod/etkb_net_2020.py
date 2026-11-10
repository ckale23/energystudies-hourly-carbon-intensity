"""ETKB-EVCED FRM-042 Rev.00 (yayim 08.08.2022, hesaplama 09.08.2022) 2020 formu: NET elektrik uretimi basina faktorler.
Kaynak PDF: ../faktorler/etkb/ETKB_2020_Rev00_Net_Bazli_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf, s.1-2.
Net bazli form yalnizca 2020 icin yayimlanmistir; net taban duyarlilik sinamasinda (Hakem 3, Ana yorum 3) kullanilir.
Cikti: ../faktorler/etkb_net_2020.csv"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); FK = os.path.join(HERE, "..", "faktorler")
SRC = "ETKB-EVCED FRM-042 Rev.00; hesaplama donemi 2020, yayim 09.08.2022; birim net elektrik uretimi basina"
PDF = "ETKB_2020_Rev00_Net_Bazli_Elektrik_Uretim_Tuketim_Noktasi_Emisyon_Faktorleri.pdf"
# (ETKB yakit adi, EPIAS kodlari, tCO2/MWh, tCO2-es/MWh) - form s.2 'Yakitlara Gore Elektrik Uretim Emisyon Faktorleri'
FUEL = [("Linyit", ["lignite"], 1.274, 1.279), ("Tas Komuru", ["blackCoal"], 1.095, 1.100), ("Asfaltit", ["asphaltiteCoal"], 1.171, 1.177),
        ("Ithal Komur", ["importCoal"], 0.868, 0.872), ("Dogalgaz", ["naturalGas", "lng"], 0.371, 0.376), ("Fuel Oil", ["fueloil"], 0.643, 0.644),
        ("Motorin", ["naphta"], 0.644, 0.645)]
# form s.1-2: ulusal uretim, iletim ve dagitim tuketim noktasi faktorleri (tCO2/MWh, tCO2-es/MWh)
NAT = [("uretim", 0.437, 0.440), ("iletim", 0.444, 0.447), ("dagitim", 0.481, 0.484)]

rows = [dict(tur="yakit", ad=ad, epias_kaynak=c, deger_kgCO2_per_MWh=round(co2 * 1000), deger_kgCO2e_per_MWh=round(co2e * 1000), kaynak=SRC,
             kaynak_konum=f"{PDF}, s.2, satir '{ad}'") for ad, codes, co2, co2e in FUEL for c in codes]
rows += [dict(tur="ulusal", ad=ad, epias_kaynak="", deger_kgCO2_per_MWh=round(co2 * 1000), deger_kgCO2e_per_MWh=round(co2e * 1000), kaynak=SRC,
              kaynak_konum=f"{PDF}, s.1-2") for ad, co2, co2e in NAT]
pd.DataFrame(rows).to_csv(os.path.join(FK, "etkb_net_2020.csv"), index=False)
print("yazildi:", os.path.join(FK, "etkb_net_2020.csv"), len(rows), "satir")
