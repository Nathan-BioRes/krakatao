from __future__ import annotations
import hashlib, json, os, shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import pandas as pd, requests

DEFAULT_CATALOG_URL = "https://huggingface" + ".co/datasets/NathanLS/krakatao-data/resolve/main/catalog.json"
CACHE_DIR = Path.home() / ".cache" / "krakatao"
_LOCAL: list[dict[str, Any]] = []

def _url(u: str | None = None) -> str:
    return u or os.environ.get("KRAKATAO_CATALOG_URL") or DEFAULT_CATALOG_URL

def _get(src: str, timeout: int = 60) -> bytes:
    sc = urlparse(src).scheme
    if sc in ("http", "https"):
        r = requests.get(src, timeout=timeout)
        r.raise_for_status()
        return r.content
    return Path(urlparse(src).path if sc == "file" else src).expanduser().read_bytes()

def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def add_local_dataset(path: str | Path, **meta: Any) -> dict[str, Any]:
    fp = Path(path).expanduser().resolve()
    if not fp.exists():
        raise FileNotFoundError(fp)
    ps = fp.stem.split("__")
    row = {
        "id": meta.pop("id", fp.stem), "filename": fp.name,
        "sea": meta.pop("sea", ps[0] if ps else "local"),
        "category": meta.pop("category", ps[1] if len(ps) > 1 else "custom"),
        "grid": meta.pop("grid", ps[2] if len(ps) > 2 else "custom"),
        "period": meta.pop("period", ps[3] if len(ps) > 3 else "local"),
        "level": meta.pop("level", "local"), "year": meta.pop("year", None),
        "month": meta.pop("month", None), "keywords": ["local", "session"],
        "sha256": _sha(fp), "size_bytes": fp.stat().st_size, "url": str(fp),
    }
    row.update(meta)
    _LOCAL[:] = [x for x in _LOCAL if x.get("id") != row["id"]] + [row]
    return row

def clear_local_datasets() -> None:
    _LOCAL.clear()

def fetch_catalog(catalog_url=None, cache_dir=None, refresh=False) -> dict[str, Any]:
    d = Path(cache_dir) if cache_dir else CACHE_DIR
    d.mkdir(parents=True, exist_ok=True)
    cf, src = d / "catalog.json", _url(catalog_url)
    if refresh or not cf.exists() or urlparse(src).scheme not in ("http", "https"):
        data = json.loads(_get(src).decode("utf-8"))
        cf.write_text(json.dumps(data, indent=2), encoding="utf-8")
    else:
        data = json.loads(cf.read_text(encoding="utf-8"))
    return {**data, "datasets": list(data.get("datasets", [])) + list(_LOCAL)}

def search_catalog(*, sea=None, category=None, grid=None, level=None, year=None, month=None, query=None, catalog_url=None, cache_dir=None, refresh=False):
    q = query.strip().lower() if query else None
    out = []
    for it in fetch_catalog(catalog_url, cache_dir, refresh).get("datasets", []):
        if sea and it.get("sea") != sea: continue
        if category and it.get("category") != category: continue
        if grid and it.get("grid") != grid: continue
        if level and it.get("level") != level: continue
        if year is not None and it.get("year") != year: continue
        if month is not None and it.get("month") != month: continue
        if q and q not in " ".join([str(it.get(k, "")) for k in ("id", "sea", "category", "grid", "period")] + list(it.get("keywords", []))).lower():
            continue
        out.append(it)
    return out

def list_datasets(**kw) -> list[str]:
    return [str(x.get("id") or str(x.get("filename", "")).removesuffix(".parquet")) for x in search_catalog(**kw)]

def _find(did: str, catalog_url=None, cache_dir=None) -> dict[str, Any]:
    cid = did.removesuffix(".parquet")
    for it in fetch_catalog(catalog_url, cache_dir).get("datasets", []):
        if it.get("id") == cid or it.get("filename") == did:
            return it
    raise KeyError(did)

def pull_dataset(dataset_id: str, out=None, *, catalog_url=None, cache_dir=None) -> Path:
    it = _find(dataset_id, catalog_url, cache_dir)
    fd = (Path(cache_dir) if cache_dir else CACHE_DIR) / "files"
    fd.mkdir(parents=True, exist_ok=True)
    fn = it.get("filename") or f"{it['id']}.parquet"
    cp, exp = fd / fn, it.get("sha256")
    if not cp.exists() or (exp and _sha(cp) != exp):
        cp.write_bytes(_get(it["url"], 180))
        if exp and _sha(cp) != exp:
            cp.unlink(missing_ok=True)
            raise ValueError(f"Checksum mismatch: {fn}")
    if out is not None:
        op = Path(out).expanduser()
        dst = op / fn if op.is_dir() or str(out).endswith(("/", "\\")) else op
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cp, dst)
        return dst
    return cp

def load_dataset(dataset_id: str, *, catalog_url=None, cache_dir=None) -> pd.DataFrame:
    return pd.read_parquet(pull_dataset(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir))

def preview_dataset(dataset_id: str, rows: int = 10, *, catalog_url=None, cache_dir=None) -> dict[str, Any]:
    it = _find(dataset_id, catalog_url, cache_dir)
    df = load_dataset(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    ts = pd.to_datetime(df["time"]) if "time" in df.columns else None
    qf = {int(k): int(v) for k, v in df["quality_flag"].value_counts().sort_index().items()} if "quality_flag" in df.columns else {}
    nc = [c for c in ("hs_m", "tp_s", "swell_m", "wind_dir_deg", "hs_p50_m", "p_small_craft") if c in df.columns]
    return {
        "id": it["id"], "rows": int(len(df)),
        "schema": {c: str(t) for c, t in df.dtypes.items()},
        "start_time": str(ts.min()) if ts is not None else it.get("start_date"),
        "end_time": str(ts.max()) if ts is not None else it.get("end_date"),
        "lat_bounds": [round(float(df["lat"].min()), 4), round(float(df["lat"].max()), 4)] if "lat" in df.columns else None,
        "lon_bounds": [round(float(df["lon"].min()), 4), round(float(df["lon"].max()), 4)] if "lon" in df.columns else None,
        "quality_flag_counts": qf,
        "summary": df[nc].describe().loc[["count", "mean", "min", "50%", "max"]].round(4).to_dict() if nc else {},
        "sample": df.head(rows),
    }
