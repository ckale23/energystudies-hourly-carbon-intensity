# Hourly carbon intensity of electricity generation in Türkiye, 2020-2025

Data for the article "Resource-Based Hourly Dynamic Carbon Intensity of Electricity Generation in Türkiye, 2020-2025"
(International Journal of Energy Studies).

## data/turkiye_hourly_carbon_intensity_2020_2025.csv
52,608 hourly records, 1 January 2020 00:00 to 31 December 2025 23:00, time stamps in local time (UTC+3) as published by Energy Exchange Istanbul (EXIST).

- `gen_<source>_MWh`: generation of the combined series by source (MWh). Thermal sources (natural gas, LNG, lignite, asphaltite,
  imported coal, hard coal, fuel oil, naphtha) are from the EXIST real-time generation series; renewable and other sources from the
  EXIST settlement-based power generation (SBPG) series. Source: EXIST Transparency Platform, https://seffaflik.epias.com.tr.
- `gen_total_MWh`: sum of the fifteen sources; net imports are excluded.
- `ci_setA_direct_kgCO2_per_MWh`: direct CO2 intensity with the fuel-specific factors of the Ministry of Energy and Natural Resources (MENR) for the year (2023 factors for 2024-2025).
- `ci_setA_2023factors_direct_kgCO2_per_MWh`: direct CO2 intensity with the 2023 MENR factors for all years.
- `ci_setB_direct_kgCO2_per_MWh`: direct CO2 intensity with IPCC 2006 fuel defaults and AR5 efficiencies.
- `ci_setC_lifecycle_kgCO2e_per_MWh`, `ci_setD_lifecycle_kgCO2e_per_MWh`: life-cycle intensity with AR5 medians (set C) and the
  Türkiye-specific factors of Şahin and Esen (2022) (set D).

## data/*.csv (factors)
`emisyon_faktorleri.csv`: factor sets A-D with sources; `etkb_ulusal_faktorler.csv`: MENR national and consumption-point factors
2020-2023; `etkb_net_2020.csv`: MENR net-basis factors for 2020.

## code/
- `veri/kod/epias_cek.py`: retrieval of the EXIST real-time generation and SBPG series with the eptr2 client. EXIST
  account credentials are read from a local file that is not included.
- `veri/kod/etkb_faktorleri.py`, `veri/kod/etkb_net_2020.py`: transcription of the MENR factor forms.
- `analiz/karbon_yogunlugu.py`: construction of the combined series, Eq. 1-3 of the article and all tables.
- `analiz/sekiller.py`, `analiz/viz.py`: figures.

Comments in the code are in Turkish. The code was run with Python 3.11, pandas 2.2, NumPy 2.4, Matplotlib 3.11 and eptr2 1.3.

## Running the code
1. Copy the three factor files in `data/` to `code/veri/faktorler/`.
2. Create `code/veri/kod/epias_kimlik.env` with the two lines `EPTR_USERNAME=...` and `EPTR_PASSWORD=...` for an EXIST
   Transparency Platform account, and run `python code/veri/kod/epias_cek.py`. It writes `code/veri/epias_uevm_saatlik.csv` and
   `code/veri/epias_rt_gen_saatlik.csv`.
3. Save the rows for Türkiye of the Ember yearly and monthly electricity data (https://ember-energy.org/data/) as
   `code/veri/ember/ember_turkiye_2008_2025.csv` and `code/veri/ember/ember_turkiye_aylik.csv`; they are used only for the
   comparison with Ember.
4. Run `python code/analiz/karbon_yogunlugu.py` (tables and the hourly series in `code/analiz/cikti/`) and then
   `python code/analiz/sekiller.py` (figures).

## License
The code in `code/` is released under the MIT License. The data files in `data/` are released under the
Creative Commons Attribution 4.0 International license (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/.
The EXIST and Ember source data remain subject to the terms of their providers. See `LICENSE` for the full text.
