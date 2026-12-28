from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import requests

DEFAULT_CATALOG_URL = "https://" + "huggingface.co" + "/datasets/NathanLS/krakatao-data/resolve/main/catalog.json"
CACHE_DIR = Path.home() / ".cache" / "krakatao"


def _resolve_catalog_url(catalog_url: str | None = None) -> str:
    return (
        catalog_url
        or os.environ.get("KRAKATAO_CATALOG_URL")
        or DEFAULT_CATALOG_URL
    )


def _read_source(source: str, timeout: int = 60) -> bytes:
    parsed = urlparse(source)
    if parsed.scheme in ("http", "https"):
        resp = requests.get(source, timeout=timeout)
        resp.raise_for_status()
        return resp.content
    if parsed.scheme == "file":
        return Path(parsed.path).read_bytes()
    return Path(source).expanduser().read_bytes()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_catalog(
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
    refresh: bool = False,
) -> dict[str, Any]:
    target_dir = Path(cache_dir) if cache_dir else CACHE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    cache_file = target_dir / "catalog.json"
    source = _resolve_catalog_url(catalog_url)

    if refresh or not cache_file.exists() or urlparse(source).scheme not in ("http", "https"):
        raw = _read_source(source)
        data = json.loads(raw.decode("utf-8"))
        cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return data

    return json.loads(cache_file.read_text(encoding="utf-8"))


def search_catalog(
    *,
    sea: str | None = None,
    category: str | None = None,
    grid: str | None = None,
    level: str | None = None,
    year: int | None = None,
    month: int | None = None,
    query: str | None = None,
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
    refresh: bool = False,
) -> list[dict[str, Any]]:
    catalog = fetch_catalog(catalog_url=catalog_url, cache_dir=cache_dir, refresh=refresh)
    q = query.strip().lower() if query else None
    matches: list[dict[str, Any]] = []

    for item in catalog.get("datasets", []):
        if sea and item.get("sea") != sea:
            continue
        if category and item.get("category") != category:
            continue
        if grid and item.get("grid") != grid:
            continue
        if level and item.get("level") != level:
            continue
        if year is not None and item.get("year") != year:
            continue
        if month is not None and item.get("month") != month:
            continue
        if q:
            haystack = " ".join(
                [
                    str(item.get("id", "")),
                    str(item.get("sea", "")),
                    str(item.get("category", "")),
                    str(item.get("grid", "")),
                    str(item.get("period", "")),
                    " ".join(item.get("keywords", [])),
                ]
            ).lower()
            if q not in haystack:
                continue
        matches.append(item)

    return matches


def _find_entry(
    dataset_id: str,
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    clean_id = dataset_id.removesuffix(".parquet")
    catalog = fetch_catalog(catalog_url=catalog_url, cache_dir=cache_dir)
    for item in catalog.get("datasets", []):
        if item.get("id") == clean_id or item.get("filename") == dataset_id:
            return item
    raise KeyError(f"Dataset not found in catalog: {dataset_id}")


def pull_dataset(
    dataset_id: str,
    out: str | Path | None = None,
    *,
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
) -> Path:
    entry = _find_entry(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    target_dir = (Path(cache_dir) if cache_dir else CACHE_DIR) / "files"
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = entry.get("filename") or f"{entry['id']}.parquet"
    cached_path = target_dir / filename
    expected_sha = entry.get("sha256")

    if not cached_path.exists() or (expected_sha and _sha256_file(cached_path) != expected_sha):
        payload = _read_source(entry["url"], timeout=180)
        cached_path.write_bytes(payload)
        if expected_sha:
            actual_sha = _sha256_file(cached_path)
            if actual_sha != expected_sha:
                cached_path.unlink(missing_ok=True)
                raise ValueError(
                    f"SHA-256 mismatch for {filename}: expected {expected_sha}, got {actual_sha}"
                )

    if out is not None:
        out_path = Path(out).expanduser()
        if out_path.is_dir() or str(out).endswith(("/", "\\")):
            out_path.mkdir(parents=True, exist_ok=True)
            dest = out_path / filename
        else:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            dest = out_path
        shutil.copy2(cached_path, dest)
        return dest

    return cached_path


def load_dataset(
    dataset_id: str,
    *,
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    path = pull_dataset(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    return pd.read_parquet(path)


def preview_dataset(
    dataset_id: str,
    rows: int = 10,
    *,
    catalog_url: str | None = None,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    entry = _find_entry(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    df = load_dataset(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    time_series = pd.to_datetime(df["time"]) if "time" in df.columns else None
    quality_counts = (
        {int(k): int(v) for k, v in df["quality_flag"].value_counts().sort_index().items()}
        if "quality_flag" in df.columns
        else {}
    )
    numeric_cols = [
        c for c in ("hs_m", "tp_s", "swell_m", "wind_dir_deg", "hs_p50_m", "p_small_craft")
        if c in df.columns
    ]
    summary = (
        df[numeric_cols].describe().loc[["count", "mean", "min", "50%", "max"]].round(4).to_dict()
        if numeric_cols
        else {}
    )
    return {
        "id": entry["id"],
        "rows": int(len(df)),
        "schema": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "start_time": str(time_series.min()) if time_series is not None else entry.get("start_date"),
        "end_time": str(time_series.max()) if time_series is not None else entry.get("end_date"),
        "lat_bounds": (
            [round(float(df["lat"].min()), 4), round(float(df["lat"].max()), 4)]
            if "lat" in df.columns
            else None
        ),
        "lon_bounds": (
            [round(float(df["lon"].min()), 4), round(float(df["lon"].max()), 4)]
            if "lon" in df.columns
            else None
        ),
        "quality_flag_counts": quality_counts,
        "summary": summary,
        "sample": df.head(rows),
    }
