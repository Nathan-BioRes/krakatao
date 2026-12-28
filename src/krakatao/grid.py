from __future__ import annotations
from pathlib import Path
from typing import Any
import numpy as np, pandas as pd
from .catalog import load_dataset

def show_grid(dataset_id: str, *, time=None, var="hs_m", arrows=True, overlays=None, out=None, catalog_url=None, cache_dir=None):
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError('Install plotting support: pip install "krakatao[plot]"') from exc
    df = load_dataset(dataset_id, catalog_url=catalog_url, cache_dir=cache_dir)
    if var not in df.columns:
        raise KeyError(var)
    if "time" in df.columns:
        ts = pd.to_datetime(df["time"])
        req = ts.min() if time is None else pd.to_datetime(time)
        if time is not None and ts.dt.tz is not None and req.tzinfo is None:
            req = req.tz_localize(ts.dt.tz)
        sub = df[ts == req]
        t_pick = ts.loc[(ts - req).abs().idxmin()] if sub.empty else req
        fr, t_lbl = df[ts == t_pick].copy(), str(t_pick)
    else:
        fr, t_lbl = df.copy(), "snapshot"
    vg = fr.pivot(index="lat", columns="lon", values=var)
    lats, lons = vg.index.to_numpy(), vg.columns.to_numpy()
    lon2, lat2 = np.meshgrid(lons, lats)
    fig, ax = plt.subplots(figsize=(7, 6))
    cm = plt.cm.viridis.copy()
    cm.set_bad(color="#d8d2c5")
    plt.colorbar(ax.pcolormesh(lons, lats, vg.to_numpy(), shading="nearest", cmap=cm), ax=ax, label=var)
    if arrows and "wind_dir_deg" in fr.columns:
        wd = fr.pivot(index="lat", columns="lon", values="wind_dir_deg").to_numpy()
        r = np.radians(wd)
        mk = fr.pivot(index="lat", columns="lon", values="quality_flag").to_numpy() > 0 if "quality_flag" in fr.columns else np.isfinite(wd)
        ax.quiver(lon2[mk], lat2[mk], -np.sin(r)[mk], -np.cos(r)[mk], color="white", scale=18, width=0.004)
    has_lbl = False
    for ov in overlays or []:
        pts = ov.get("points") or []
        if not pts: continue
        py, px = [float(p[0]) for p in pts], [float(p[1]) for p in pts]
        c, lbl = ov.get("color", "cyan"), ov.get("name")
        if ov.get("kind") == "points":
            ax.scatter(px, py, c=c, s=36, zorder=5, label=label if False else lbl)
        else:
            ax.plot(px, py, color=c, linewidth=2.0, zorder=5, label=lbl)
        has_lbl = has_lbl or bool(lbl)
    if has_lbl:
        ax.legend(loc="best")
    ax.set_title(f"{dataset_id.removesuffix('.parquet')} | {var} | {t_lbl}")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, linestyle=":", alpha=0.4)
    fig.tight_layout()
    if out is not None:
        op = Path(out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(op, dpi=150)
    return fig
