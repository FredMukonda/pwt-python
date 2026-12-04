"""Command line use:  python -m pwt <command> ...

    python -m pwt info
    python -m pwt download [--version 11.0] [--format stata|excel]
    python -m pwt describe [VARIABLE] [--version 10.0]
    python -m pwt countries
    python -m pwt show ZMB KEN --vars rgdpe pop --years 2015 2023
    python -m pwt export pwt.csv [--countries ZMB] [--vars ...] [--years 1990 2023]
"""

import argparse
import sys

import pandas as pd

from . import (
    DEFAULT_VERSION, PWTError, cache_dir, citation, countries, describe,
    download, load, versions,
)


def _common(p):
    p.add_argument("--version", default=DEFAULT_VERSION, help="PWT version (default %(default)s)")
    p.add_argument("--path", help="read this PWT file instead of downloading")
    p.add_argument("--offline", action="store_true", help="never use the network")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pwt", description="Penn World Table tools")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="known releases, cache folder and citation")

    p = sub.add_parser("download", help="fetch a release into the cache")
    p.add_argument("--version", default=DEFAULT_VERSION)
    p.add_argument("--format", default="stata", choices=["stata", "excel"])
    p.add_argument("--refresh", action="store_true")

    p = sub.add_parser("describe", help="variable definitions")
    p.add_argument("variable", nargs="?")
    _common(p)

    p = sub.add_parser("countries", help="list countries and year coverage")
    _common(p)

    for name in ("show", "export"):
        p = sub.add_parser(name, help="print rows" if name == "show" else "write rows to CSV/Excel")
        if name == "export":
            p.add_argument("outfile")
            p.add_argument("--countries", nargs="*")
        else:
            p.add_argument("countries", nargs="*")
        p.add_argument("--vars", nargs="*", help="variables, e.g. rgdpe pop")
        p.add_argument("--years", nargs=2, type=int, metavar=("START", "END"))
        _common(p)

    a = ap.parse_args(argv)
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    try:
        if a.cmd == "info":
            print(versions().to_string(index=False))
            print(f"\nCache folder: {cache_dir()}")
            print(f"\nPlease cite: {citation()}")
        elif a.cmd == "download":
            print(download(a.version, fmt=a.format, refresh=a.refresh))
        elif a.cmd == "describe":
            out = describe(a.variable, version=a.version, path=a.path, offline=a.offline)
            print(out if isinstance(out, str) else out.to_string(index=False))
        elif a.cmd == "countries":
            print(countries(a.version, path=a.path, offline=a.offline).to_string(index=False))
        else:
            df = load(a.version, columns=a.vars, countries=a.countries or None,
                      years=tuple(a.years) if a.years else None,
                      path=a.path, offline=a.offline)
            if a.cmd == "show":
                print(df.to_string(index=False) if len(df) <= 200 else df)
            elif a.outfile.lower().endswith((".xlsx", ".xls")):
                df.to_excel(a.outfile, index=False)
                print(f"Wrote {len(df)} rows to {a.outfile}")
            else:
                df.to_csv(a.outfile, index=False)
                print(f"Wrote {len(df)} rows to {a.outfile}")
    except PWTError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
