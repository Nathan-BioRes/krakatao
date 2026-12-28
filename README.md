# krakatao

Lightweight catalog reader, previewer, downloader, and local cache (`~/.cache/krakatao/`) for prebuilt ASEAN marine hazard Parquet datasets hosted on [Hugging Face Datasets (`NathanLS/krakatao-data`)](https://huggingface.co). It does not call third-party weather APIs or run simulations on the user's machine, and it is a research dataset tool—not a replacement for official BMKG navigation advisories.

## Quickstart

```bash
pip install krakatao
```

## Try in Google Colab

[![Open In Colab](https://google.com)](https://google.com)

## Functions & CLI

### CLI (`krakatao`)

- `krakatao search [--sea ID] [--category ID] [--grid GRID] [--level monthly|yearly] [--year YYYY] [--month M] [--query TEXT] [--refresh]` — Filter cached or refreshed catalog entries.
- `krakatao preview <dataset-id> [--rows N]` — Print schema, time/coordinate bounds, `quality_flag` counts, and sample rows.
- `krakatao pull <dataset-id> [--out PATH]` — Download, SHA-256 verify, and cache a Parquet file (optionally copying to `--out`).

### Python API (`import krakatao`)

- `fetch_catalog(catalog_url=None, cache_dir=None, refresh=False)` — Load or refresh `catalog.json`.
- `search_catalog(...)` — Filter catalog entries locally by basin, category, grid, period, or free-text query.
- `pull_dataset(dataset_id, out=None, ...)` — Download, verify checksum, and cache a dataset file.
- `preview_dataset(dataset_id, rows=10, ...)` — Return schema, bounds, `quality_flag` counts, summary stats, and sample rows.
- `load_dataset(dataset_id, ...)` — Return the verified dataset as a `pandas.DataFrame`.

## Dataset Naming Convention

```text
{sea}__{category}__{grid}__{period}.parquet
```

- `sea`: IHO S-23 (3rd ed., 1953) basins — `s23_46_malacca_singapore` and `s23_49_south_china_sea` in v0.1.0.
- `category`: `waves_swell` in v0.1.0 (`wind`, `tides`, `pollutant`, `static_obstacle`, and `rare_event` planned).
- `grid`: `12x12` or `24x24`.
- `period`: `YYYY-MM` (monthly) or `YYYY-all` (yearly summary).

## Licenses & Attribution

- **Source code:** MIT License (`LICENSE`).
- **Datasets:** Creative Commons Attribution 4.0 International (**CC BY 4.0**), https://creativecommons.org.
- **Weather & marine source data:** Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). Derived datasets add fetch-limited local wind-wave synthesis, linear gap imputation (up to 3 hours), spatially correlated 2-state Markov Log-OU ensemble quantiles, vessel exceedance probabilities, steepness flags, and `12x12` subsampling from `24x24`.
- **Basin naming standard:** IHO Special Publication No. 23, 3rd Edition (1953).

## Citing

```text
Lucas, N. (2026). krakatao (v0.1.0) [Software and marine hazard dataset catalog]. https://github.com

Zippenfenig, P. (2023). Open-Meteo.com Weather API [Computer software]. Zenodo. https://doi.org

International Hydrographic Bureau (1953). Limits of Oceans and Seas, Special Publication No. 23, 3rd Edition. Monaco: International Hydrographic Organization.
```
