import hashlib
import json
from pathlib import Path

import pandas as pd

from krakatao import (
    fetch_catalog,
    load_dataset,
    preview_dataset,
    pull_dataset,
    search_catalog,
)


def _write_fixture(tmp_path: Path) -> Path:
    pq_name = "selat_malaka__waves_swell__12x12__2025-01.parquet"
    pq_path = tmp_path / pq_name
    df = pd.DataFrame(
        {
            "time": pd.to_datetime(["2025-01-01 00:00", "2025-01-01 01:00"]),
            "lat": pd.Series([1.0, 1.1], dtype="float32"),
            "lon": pd.Series([103.5, 103.6], dtype="float32"),
            "quality_flag": pd.Series([0, 1], dtype="int8"),
            "hs_m": pd.Series([float("nan"), 0.85], dtype="float32"),
            "tp_s": pd.Series([float("nan"), 5.4], dtype="float32"),
            "swell_m": pd.Series([float("nan"), 0.42], dtype="float32"),
            "wind_dir_deg": pd.Series([45.0, 48.0], dtype="float32"),
            "hs_p50_m": pd.Series([float("nan"), 0.84], dtype="float32"),
            "p_small_craft": pd.Series([float("nan"), 0.12], dtype="float32"),
        }
    )
    df.to_parquet(pq_path, compression="snappy", index=False)
    sha = hashlib.sha256(pq_path.read_bytes()).hexdigest()

    cat_path = tmp_path / "catalog.json"
    cat_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "name": "krakatao MVP archive",
                "license": "CC BY 4.0",
                "datasets": [
                    {
                        "id": "selat_malaka__waves_swell__12x12__2025-01",
                        "filename": pq_name,
                        "sea": "selat_malaka",
                        "category": "waves_swell",
                        "grid": "12x12",
                        "level": "monthly",
                        "year": 2025,
                        "month": 1,
                        "period": "2025-01",
                        "keywords": ["waves", "swell", "malacca", "wind arrow"],
                        "start_date": "2025-01-01",
                        "end_date": "2025-01-01",
                        "rows": 2,
                        "sha256": sha,
                        "size_bytes": pq_path.stat().st_size,
                        "url": str(pq_path),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return cat_path


def test_catalog_roundtrip(tmp_path: Path) -> None:
    cat_path = _write_fixture(tmp_path)
    cache_dir = tmp_path / "cache"

    cat = fetch_catalog(catalog_url=str(cat_path), cache_dir=cache_dir, refresh=True)
    assert len(cat["datasets"]) == 1

    hits = search_catalog(
        sea="selat_malaka",
        category="waves_swell",
        grid="12x12",
        query="swell",
        catalog_url=str(cat_path),
        cache_dir=cache_dir,
    )
    assert len(hits) == 1

    pulled = pull_dataset(
        "selat_malaka__waves_swell__12x12__2025-01",
        out=tmp_path / "copied.parquet",
        catalog_url=str(cat_path),
        cache_dir=cache_dir,
    )
    assert pulled.exists()

    loaded = load_dataset(
        "selat_malaka__waves_swell__12x12__2025-01",
        catalog_url=str(cat_path),
        cache_dir=cache_dir,
    )
    assert len(loaded) == 2

    prev = preview_dataset(
        "selat_malaka__waves_swell__12x12__2025-01",
        rows=1,
        catalog_url=str(cat_path),
        cache_dir=cache_dir,
    )
    assert prev["quality_flag_counts"] == {0: 1, 1: 1}
