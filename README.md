# krakatao

Lightweight catalog reader, previewer, downloader, and local cache (`~/.cache/krakatao/`) for prebuilt marine hazard Parquet datasets hosted on [Hugging Face Datasets (`NathanLS/krakatao-data`)](https://huggingface.co).

`krakatao` does **not** call third-party weather APIs or run stochastic simulations on the user's machine. It is a research dataset catalog CLI and is **not** a replacement for official BMKG navigation advisories.

## Quickstart

```bash
pip install krakatao
krakatao search --sea selat_malaka --category waves_swell --grid 12x12
krakatao preview selat_malaka__waves_swell__12x12__2025-01 --rows 8
krakatao pull selat_malaka__waves_swell__12x12__2025-01 --out ./data
```

## Dataset Naming Convention

Files use four double-underscore slots so humans and search indexers can parse them unambiguously:

```text
{sea}__{category}__{grid}__{period}.parquet
```

- `sea`: `selat_malaka`, `laut_natuna` in v0.1.0 (designed to expand across ASEAN seas)
- `category`: `waves_swell` in v0.1.0 (`wind`, `tides`, `pollutant`, `static_obstacle`, `rare_event` planned)
- `grid`: `12x12` or `24x24`
- `period`: `YYYY-MM` (monthly) or `YYYY-all` (yearly summary)

## Licenses & Attribution

- **Source code:** MIT License (`LICENSE`).
- **Datasets:** Creative Commons Attribution 4.0 International (**CC BY 4.0**).
- **Source weather data attribution:** Weather data by Open-Meteo.com (CC BY 4.0), https://open-meteo.com