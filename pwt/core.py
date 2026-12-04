"""Load, cache and describe Penn World Table data."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple, Union

import pandas as pd

from ._legend10 import LEGEND_10
from ._sources import CITATION, DEFAULT_VERSION, RELEASES

_PKG_DATA = Path(__file__).resolve().parent / "data"
_USER_AGENT = "pwt-python (+https://www.rug.nl/ggdc/productivity/pwt/)"

YearsArg = Union[None, int, Tuple[int, int], Sequence[int], range]


class PWTError(RuntimeError):
    """Raised when PWT data cannot be found, downloaded or read."""


# --------------------------------------------------------------------------
# cache location
# --------------------------------------------------------------------------
def cache_dir() -> Path:
    """Folder where downloaded PWT files are kept.

    Set the ``PWT_DATA_DIR`` environment variable to use another folder.
    """
    env = os.environ.get("PWT_DATA_DIR")
    if env:
        path = Path(env).expanduser()
    elif sys.platform.startswith("win"):
        path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "pwt" / "cache"
    else:
        base = os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")
        path = Path(base) / "pwt"
    path.mkdir(parents=True, exist_ok=True)
    return path


def clear_cache() -> None:
    """Delete downloaded files and forget data loaded in this session."""
    folder = cache_dir()
    for item in folder.iterdir():
        if item.is_file() and item.name.startswith("pwt"):
            item.unlink()
    _read_cached.cache_clear()


def versions() -> pd.DataFrame:
    """Table of the PWT releases this package knows about."""
    rows = []
    for ver, meta in RELEASES.items():
        rows.append(
            {
                "version": ver,
                "label": meta["label"],
                "coverage": meta.get("coverage", ""),
                "source": "bundled" if "bundled" in meta else "download",
                "cached": _cached_file(ver) is not None,
                "default": ver == DEFAULT_VERSION,
            }
        )
    return pd.DataFrame(rows)


def citation() -> str:
    """How to cite the Penn World Table."""
    return CITATION


# --------------------------------------------------------------------------
# download
# --------------------------------------------------------------------------
def _release(version: str) -> dict:
    version = str(version)
    if version not in RELEASES:
        known = ", ".join(RELEASES)
        raise PWTError(f"Unknown PWT version {version!r}. Known versions: {known}")
    return RELEASES[version]


def _cached_file(version: str) -> Optional[Path]:
    meta = RELEASES[str(version)]
    if "bundled" in meta:
        return _PKG_DATA / meta["bundled"]
    for ext in (".dta", ".xlsx"):
        path = cache_dir() / f"{meta['stem']}{ext}"
        if path.exists() and path.stat().st_size > 0:
            return path
    return None


def _sniff(path: Path) -> str:
    """Tell a Stata, Excel or CSV file apart from its first bytes."""
    with open(path, "rb") as fh:
        head = fh.read(16)
    if head.startswith(b"PK"):
        return "excel"
    if head.startswith(b"<stata_dta>") or head[:1] in (b"\x71", b"\x72", b"\x73"):
        return "stata"
    if head.startswith(b"BZh"):
        return "csv.bz2"
    if head.lstrip().lower().startswith((b"<!doctype", b"<html")):
        return "html"
    return "csv"


def download(
    version: str = DEFAULT_VERSION,
    fmt: str = "stata",
    refresh: bool = False,
    progress: bool = True,
) -> Path:
    """Download a PWT release into the cache folder and return its path.

    ``fmt`` is ``"stata"`` (smaller, carries variable labels) or ``"excel"``.
    Files that are already cached are reused unless ``refresh=True``.
    """
    meta = _release(version)
    if "bundled" in meta:
        return _PKG_DATA / meta["bundled"]
    if fmt not in meta["files"]:
        raise PWTError(f"Format {fmt!r} not available; choose from {list(meta['files'])}")

    ext = ".dta" if fmt == "stata" else ".xlsx"
    target = cache_dir() / f"{meta['stem']}{ext}"
    if target.exists() and target.stat().st_size > 0 and not refresh:
        return target

    url = meta["files"][fmt]
    if progress:
        print(f"Downloading {meta['label']} ({fmt}) from {url}", file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    tmp = tempfile.NamedTemporaryFile(delete=False, dir=cache_dir(), suffix=".part")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, tmp:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = resp.read(1 << 16)
                if not chunk:
                    break
                tmp.write(chunk)
                done += len(chunk)
                if progress and total:
                    pct = 100 * done / total
                    print(f"\r  {done / 1e6:5.1f} / {total / 1e6:.1f} MB ({pct:3.0f}%)",
                          end="", file=sys.stderr)
        if progress:
            print(file=sys.stderr)
        kind = _sniff(Path(tmp.name))
        if kind != fmt:
            raise PWTError(
                f"Expected a {fmt} file from {url} but received {kind}. "
                "The download link may have changed; check "
                "https://www.rug.nl/ggdc/productivity/pwt/"
            )
        shutil.move(tmp.name, target)
    except (urllib.error.URLError, OSError) as exc:
        raise PWTError(
            f"Could not download {meta['label']} from {url}: {exc}\n"
            "Options: download the file yourself from "
            "https://www.rug.nl/ggdc/productivity/pwt/ and call "
            "pwt.load(path='pwt110.dta'), or use the bundled pwt.load(version='10.0')."
        ) from exc
    finally:
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    _read_cached.cache_clear()
    return target


# --------------------------------------------------------------------------
# reading files
# --------------------------------------------------------------------------
def _legend_from_excel(xls: pd.ExcelFile) -> pd.DataFrame:
    name = next((s for s in xls.sheet_names if s.strip().lower() == "legend"), None)
    if name is None:
        return pd.DataFrame(columns=["group", "variable", "definition"])
    raw = xls.parse(name, header=None, dtype=str).dropna(how="all")
    raw = raw.dropna(axis=1, how="all")
    rows, group = [], ""
    for _, r in raw.iterrows():
        cells = [c.strip() for c in r.tolist() if isinstance(c, str) and c.strip()]
        if not cells:
            continue
        if cells[0].lower().startswith("variable name"):
            continue
        if len(cells) == 1:
            group = cells[0]
        else:
            rows.append({"group": group, "variable": cells[0], "definition": " ".join(cells[1:])})
    return pd.DataFrame(rows, columns=["group", "variable", "definition"])


def _data_from_excel(xls: pd.ExcelFile) -> pd.DataFrame:
    order = sorted(xls.sheet_names, key=lambda s: s.strip().lower() != "data")
    for sheet in order:
        head = xls.parse(sheet, nrows=5)
        if "countrycode" in [str(c).strip().lower() for c in head.columns]:
            return xls.parse(sheet)
    raise PWTError("No sheet with a 'countrycode' column found in the Excel file.")


def read_file(path: Union[str, Path]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Read any PWT file (Stata, Excel or CSV) into ``(data, legend)``."""
    path = Path(path).expanduser()
    if not path.exists():
        raise PWTError(f"File not found: {path}")
    kind = _sniff(path)
    if kind == "stata":
        with pd.read_stata(path, iterator=True, convert_categoricals=False) as reader:
            labels = reader.variable_labels()
            data = reader.read()
        legend = pd.DataFrame(
            [{"group": "", "variable": k, "definition": v} for k, v in labels.items()]
        )
    elif kind == "excel":
        with pd.ExcelFile(path) as xls:
            data = _data_from_excel(xls)
            legend = _legend_from_excel(xls)
    elif kind in ("csv", "csv.bz2"):
        data = pd.read_csv(path, compression="bz2" if kind == "csv.bz2" else None)
        legend = pd.DataFrame(columns=["group", "variable", "definition"])
    else:
        raise PWTError(f"{path} does not look like a PWT data file (detected: {kind}).")
    return _tidy(data), legend


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "year" in df.columns:
        df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    for col in ("countrycode", "country", "currency_unit"):
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
    return df.sort_values([c for c in ("countrycode", "year") if c in df.columns]).reset_index(drop=True)


@lru_cache(maxsize=4)
def _read_cached(path_str: str, mtime: float) -> Tuple[pd.DataFrame, pd.DataFrame]:
    return read_file(path_str)


def _resolve(version: str, path, refresh: bool, offline: bool) -> Tuple[Path, str]:
    if path is not None:
        return Path(path).expanduser(), "file"
    meta = _release(version)
    if "bundled" in meta:
        return _PKG_DATA / meta["bundled"], str(version)
    cached = None if refresh else _cached_file(version)
    if cached is not None:
        return cached, str(version)
    if offline:
        raise PWTError(
            f"{meta['label']} is not in the cache ({cache_dir()}) and offline=True. "
            "Run pwt.download() once while online, or use version='10.0'."
        )
    try:
        return download(version, fmt="stata", refresh=refresh), str(version)
    except PWTError as first:
        try:
            return download(version, fmt="excel", refresh=refresh), str(version)
        except PWTError:
            raise first


def _full(version, path, refresh, offline):
    file, ver = _resolve(version, path, refresh, offline)
    data, legend = _read_cached(str(file), file.stat().st_mtime)
    if ver == "10.0" and legend.empty:
        legend = pd.DataFrame(LEGEND_10, columns=["group", "variable", "definition"])
    return data, legend


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
def _match_countries(df: pd.DataFrame, countries: Union[str, Iterable[str]]) -> pd.Series:
    if isinstance(countries, str):
        countries = [countries]
    wanted = {str(c).strip().lower() for c in countries}
    codes = df["countrycode"].str.lower()
    names = df["country"].str.lower()
    mask = codes.isin(wanted) | names.isin(wanted)
    found = set(codes[mask]) | set(names[mask])
    missing = sorted(wanted - found)
    if missing:
        raise PWTError(f"Not found in PWT: {missing}. See pwt.countries() for valid codes.")
    return mask


def _match_years(df: pd.DataFrame, years: YearsArg) -> pd.Series:
    if isinstance(years, int):
        return df["year"] == years
    if isinstance(years, tuple) and len(years) == 2:
        start, end = years
        mask = pd.Series(True, index=df.index)
        if start is not None:
            mask &= df["year"] >= start
        if end is not None:
            mask &= df["year"] <= end
        return mask
    return df["year"].isin(list(years))


def load(
    version: str = DEFAULT_VERSION,
    columns: Optional[Sequence[str]] = None,
    countries: Union[None, str, Iterable[str]] = None,
    years: YearsArg = None,
    path: Union[None, str, Path] = None,
    refresh: bool = False,
    offline: bool = False,
    description: bool = False,
) -> pd.DataFrame:
    """Return Penn World Table data as a long DataFrame (one row per country-year).

    Parameters
    ----------
    version : "11.0" (default, downloaded once then cached) or "10.0" (bundled).
    columns : variables to keep, e.g. ["rgdpe", "pop"]. Identifiers are always kept.
    countries : ISO3 codes or country names, e.g. "ZMB" or ["Zambia", "KEN"].
    years : a year (2019), an inclusive range as a tuple ((1990, 2019)), or a list.
    path : read a PWT file you already have (.dta, .xlsx or .csv) instead.
    refresh : download again even if a cached copy exists.
    offline : never try the network; fail if the release is not cached.
    description : kept for compatibility with the old ``pwtdata.load``; prints the
        variable definitions and returns them instead of the data.
    """
    if description:
        legend = describe(version=version, path=path)
        print(legend.to_string(index=False))
        return legend

    data, _ = _full(version, path, refresh, offline)
    mask = pd.Series(True, index=data.index)
    if countries is not None:
        mask &= _match_countries(data, countries)
    if years is not None:
        mask &= _match_years(data, years)
    out = data.loc[mask]

    if columns is not None:
        if isinstance(columns, str):
            columns = [columns]
        cols = [c.lower() for c in columns]
        unknown = [c for c in cols if c not in data.columns]
        if unknown:
            raise PWTError(f"Unknown variables {unknown}. See pwt.describe() for the list.")
        ids = [c for c in ("countrycode", "country", "currency_unit", "year") if c in data.columns]
        out = out[ids + [c for c in cols if c not in ids]]
    return out.reset_index(drop=True).copy()


def describe(
    variable: Optional[str] = None,
    version: str = DEFAULT_VERSION,
    path: Union[None, str, Path] = None,
    offline: bool = False,
):
    """Variable definitions as a DataFrame, or one definition as a string."""
    _, legend = _full(version, path, False, offline)
    if variable is None:
        return legend.reset_index(drop=True)
    hit = legend.loc[legend["variable"].str.lower() == variable.lower(), "definition"]
    if hit.empty:
        raise PWTError(f"No definition for {variable!r} in PWT {version}.")
    return hit.iloc[0]


def countries(version: str = DEFAULT_VERSION, path=None, offline: bool = False) -> pd.DataFrame:
    """Country codes, names and the years each country covers."""
    data, _ = _full(version, path, False, offline)
    g = data.groupby(["countrycode", "country"], observed=True)["year"]
    return g.agg(first_year="min", last_year="max").reset_index()


def wide(
    variable: str,
    version: str = DEFAULT_VERSION,
    countries: Union[None, str, Iterable[str]] = None,
    years: YearsArg = None,
    path=None,
    offline: bool = False,
) -> pd.DataFrame:
    """One variable as a year-by-country table (rows: years, columns: ISO3 codes)."""
    df = load(version, columns=[variable], countries=countries, years=years,
              path=path, offline=offline)
    table = df.pivot(index="year", columns="countrycode", values=variable.lower())
    table.columns.name = None
    return table
