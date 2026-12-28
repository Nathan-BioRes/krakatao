import hashlib, json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from krakatao import (
    add_local_dataset, clear_local_datasets, list_datasets,
    load_dataset, preview_dataset, pull_dataset, search_catalog, show_grid,
)

def test_v02(tmp_path: Path) -> None:
    clear_local_datasets()
    fn = "s23_46_malacca_singapore__waves_swell__12x12__2025-01.parquet"
    pq = tmp_path / fn
    pd.DataFrame({
        "time": pd.to_datetime(["2025-01-01 00:00"] * 4),
        "lat": pd.Series([0.9, 0.9, 1.1, 1.1], dtype="float32"),
        "lon": pd.Series([104.0, 104.4, 104.0, 104.4], dtype="float32"),
        "quality_flag": pd.Series([0, 1, 1, 1], dtype="int8"),
        "hs_m": pd.Series([float("nan"), 0.6, 0.8, 0.9], dtype="float32"),
        "wind_dir_deg": pd.Series([45.0, 50.0, 55.0, 60.0], dtype="float32"),
    }).to_parquet(pq, compression="snappy", index=False)
    cat = tmp_path / "catalog.json"
    cat.write_text(json.dumps({"schema_version": 1, "datasets": [{
        "id": pq.stem, "filename": fn, "sea": "s23_46_malacca_singapore",
        "category": "waves_swell", "grid": "12x12", "level": "monthly",
        "year": 2025, "month": 1, "period": "2025-01", "rows": 4,
        "sha256": hashlib.sha256(pq.read_bytes()).hexdigest(),
        "size_bytes": pq.stat().st_size, "url": str(pq),
    }]}), encoding="utf-8")
    cd = tmp_path / "cache"
    assert list_datasets(catalog_url=str(cat), cache_dir=cd, refresh=True) == [pq.stem]
    assert len(search_catalog(sea="s23_46_malacca_singapore", catalog_url=str(cat), cache_dir=cd)) == 1
    assert len(load_dataset(pq.stem, catalog_url=str(cat), cache_dir=cd)) == 4
    assert preview_dataset(pq.stem, rows=2, catalog_url=str(cat), cache_dir=cd)["rows"] == 4
    assert pull_dataset(pq.stem, out=tmp_path / "cp.parquet", catalog_url=str(cat), cache_dir=cd).exists()
    loc = tmp_path / "custom__waves_swell__12x12__2025-01.parquet"
    loc.write_bytes(pq.read_bytes())
    add_local_dataset(loc)
    assert loc.stem in list_datasets(catalog_url=str(cat), cache_dir=cd)
    png = tmp_path / "g.png"
    fig = show_grid(pq.stem, overlays=[{"name": "ferry", "points": [(0.93, 104.44), (1.13, 104.05)]}], out=png, catalog_url=str(cat), cache_dir=cd)
    plt.close(fig)
    assert png.exists()
    clear_local_datasets()
