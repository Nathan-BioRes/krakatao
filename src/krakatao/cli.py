from __future__ import annotations

import argparse

from rich.console import Console
from rich.table import Table

from .catalog import preview_dataset, pull_dataset, search_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="krakatao",
        description="Catalog CLI for prebuilt ASEAN marine hazard Parquet datasets.",
    )
    parser.add_argument("--catalog-url", default=None, help="Override catalog.json URL or path.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search catalog entries.")
    p_search.add_argument("--sea", default=None)
    p_search.add_argument("--category", default=None)
    p_search.add_argument("--grid", default=None)
    p_search.add_argument("--level", choices=["monthly", "yearly"], default=None)
    p_search.add_argument("--year", type=int, default=None)
    p_search.add_argument("--month", type=int, default=None)
    p_search.add_argument("--query", default=None)
    p_search.add_argument("--refresh", action="store_true")

    p_prev = sub.add_parser("preview", help="Preview schema, stats, and sample rows.")
    p_prev.add_argument("dataset_id")
    p_prev.add_argument("--rows", type=int, default=10)

    p_pull = sub.add_parser("pull", help="Download and verify a Parquet dataset.")
    p_pull.add_argument("dataset_id")
    p_pull.add_argument("--out", default=None)

    args = parser.parse_args(argv)
    console = Console()

    if args.command == "search":
        hits = search_catalog(
            sea=args.sea,
            category=args.category,
            grid=args.grid,
            level=args.level,
            year=args.year,
            month=args.month,
            query=args.query,
            catalog_url=args.catalog_url,
            refresh=args.refresh,
        )
        table = Table(title=f"krakatao catalog ({len(hits)} datasets)")
        for col in ("ID", "Sea", "Category", "Grid", "Period", "Rows", "Size MB"):
            table.add_column(col)
        for item in hits:
            table.add_row(
                str(item.get("id", "")),
                str(item.get("sea", "")),
                str(item.get("category", "")),
                str(item.get("grid", "")),
                str(item.get("period", "")),
                str(item.get("rows", "")),
                f"{item.get('size_bytes', 0) / 1e6:.2f}",
            )
        console.print(table)
        return 0

    if args.command == "preview":
        info = preview_dataset(
            args.dataset_id,
            rows=args.rows,
            catalog_url=args.catalog_url,
        )
        console.print(f"[bold]{info['id']}[/bold] | rows={info['rows']}")
        console.print(f"time: {info['start_time']} -> {info['end_time']}")
        console.print(f"lat: {info['lat_bounds']} | lon: {info['lon_bounds']}")
        console.print(f"quality_flag counts: {info['quality_flag_counts']}")

        sample = info["sample"]
        table = Table(title=f"Sample ({len(sample)} rows)")
        for col in sample.columns:
            table.add_column(str(col))
        for _, row in sample.iterrows():
            table.add_row(*[str(v) for v in row.tolist()])
        console.print(table)
        return 0

    dest = pull_dataset(
        args.dataset_id,
        out=args.out,
        catalog_url=args.catalog_url,
    )
    console.print(f"Saved verified dataset to: {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
