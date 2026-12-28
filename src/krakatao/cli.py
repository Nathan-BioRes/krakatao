from __future__ import annotations
import argparse
from rich.console import Console
from rich.table import Table
from .catalog import list_datasets, preview_dataset, pull_dataset, search_catalog
from .grid import show_grid

def _add_filters(p):
    for k in ("sea", "category", "grid", "query"):
        p.add_argument(f"--{k}", default=None)
    p.add_argument("--level", choices=["monthly", "yearly"], default=None)
    p.add_argument("--year", type=int, default=None)
    p.add_argument("--month", type=int, default=None)
    p.add_argument("--refresh", action="store_true")

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="krakatao")
    ap.add_argument("--catalog-url", default=None)
    sp = ap.add_subparsers(dest="cmd", required=True)
    _add_filters(sp.add_parser("browse"))
    _add_filters(sp.add_parser("search"))
    pg = sp.add_parser("grid")
    pg.add_argument("dataset_id")
    pg.add_argument("--var", default="hs_m")
    pg.add_argument("--time", default=None)
    pg.add_argument("--no-arrows", action="store_true")
    pg.add_argument("--out", default=None)
    pp = sp.add_parser("preview")
    pp.add_argument("dataset_id")
    pp.add_argument("--rows", type=int, default=10)
    pl = sp.add_parser("pull")
    pl.add_argument("dataset_id")
    pl.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    con = Console()
    if a.cmd == "browse":
        for nm in list_datasets(sea=a.sea, category=a.category, grid=a.grid, level=a.level, year=a.year, month=a.month, query=a.query, catalog_url=a.catalog_url, refresh=a.refresh):
            print(nm)
        return 0
    if a.cmd == "grid":
        of = a.out or f"{a.dataset_id.removesuffix('.parquet')}.png"
        show_grid(a.dataset_id, time=a.time, var=a.var, arrows=not a.no_arrows, out=of, catalog_url=a.catalog_url)
        print("Saved:", of)
        return 0
    if a.cmd == "search":
        hits = search_catalog(sea=a.sea, category=a.category, grid=a.grid, level=a.level, year=a.year, month=a.month, query=a.query, catalog_url=a.catalog_url, refresh=a.refresh)
        tb = Table(title=f"krakatao ({len(hits)})")
        for c in ("ID", "Sea", "Category", "Grid", "Period", "Rows", "MB"):
            tb.add_column(c)
        for it in hits:
            tb.add_row(str(it.get("id", "")), str(it.get("sea", "")), str(it.get("category", "")), str(it.get("grid", "")), str(it.get("period", "")), str(it.get("rows", "")), f"{it.get('size_bytes', 0)/1e6:.2f}")
        con.print(tb)
        return 0
    if a.cmd == "preview":
        inf = preview_dataset(a.dataset_id, rows=a.rows, catalog_url=a.catalog_url)
        con.print(f"{inf['id']} | rows={inf['rows']} | flags={inf['quality_flag_counts']}")
        con.print(f"{inf['start_time']} -> {inf['end_time']}")
        return 0
    print("Saved:", pull_dataset(a.dataset_id, out=a.out, catalog_url=a.catalog_url))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
