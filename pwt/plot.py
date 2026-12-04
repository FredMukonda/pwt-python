"""Quick, clean charts of PWT data (needs matplotlib:  pip install matplotlib).

    pwt.plot("rgdpe", ["ZMB", "MWI", "TZA"], per_capita=True)
    pwt.plot("rgdpna", ["ZMB", "KEN"], index_to=2000)
    pwt.bar("hc", year=2019, countries=["ZMB", "MWI", "TZA", "ZWE", "MOZ"])
"""

from __future__ import annotations

import math
import re

from typing import Iterable, Optional, Sequence, Union

import pandas as pd

from ._sources import DEFAULT_VERSION
from .core import PWTError, describe, load

# Colour-blind-checked categorical order; colours are given out in this order,
# following the order you list the countries, never re-shuffled.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600",
          "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK_2 = "#666666"
GRID = "#e6e6e6"


def _plt():
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise PWTError("Plotting needs matplotlib:  pip install matplotlib") from exc
    return plt


def _style(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelsize=9, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _label(variable, version, path, per_capita, index_to):
    try:
        text = describe(variable, version=version, path=path)
    except PWTError:
        text = variable
    if index_to is not None:  # units don't matter once rebased
        text = re.sub(r"\s*\(in [^)]*\)", "", text)
    if per_capita:
        text = text.replace("in mil. ", "in ").replace("(in millions)", "")
        text = f"{text.strip()}, per person"
    if index_to is not None:
        text = f"{text} (index, {index_to} = 100)"
    return text


def _values(variable, countries, years, version, path, per_capita):
    cols = [variable] + (["pop"] if per_capita and variable != "pop" else [])
    df = load(version, columns=cols, countries=countries, years=years, path=path)
    if per_capita:
        if "pop" not in df:
            raise PWTError("per_capita=True needs the 'pop' variable.")
        df[variable] = df[variable] / df["pop"]
    return df


def _place_end_labels(ax, ends, gap_px=13):
    """Write labels at line ends, nudged apart vertically so they never overlap."""
    if not ends:
        return
    ax.figure.canvas.draw()  # fix the axis limits before measuring
    to_px, to_data = ax.transData, ax.transData.inverted()
    items = sorted(((to_px.transform((x, y))[1], lab, x, y) for lab, x, y in ends))
    placed = []
    for py, lab, x, y in items:
        if placed and py - placed[-1][0] < gap_px:
            py = placed[-1][0] + gap_px
        placed.append([py, lab, x, y])
    # if the stack ran off the top, shift it back down
    top = to_px.transform((0, ax.get_ylim()[1]))[1]
    over = placed[-1][0] - top
    if over > 0:
        for p in placed:
            p[0] -= over
    for py, lab, x, y in placed:
        dy = py - to_px.transform((x, y))[1]
        ax.annotate(lab, (x, y), xytext=(7, dy * 72 / ax.figure.dpi),
                    textcoords="offset points", va="center", fontsize=9, color=INK)


def plot(
    variable: str,
    countries: Union[str, Sequence[str]],
    years=None,
    version: str = DEFAULT_VERSION,
    per_capita: bool = False,
    index_to: Optional[int] = None,
    log: bool = False,
    title: Optional[str] = None,
    path=None,
    ax=None,
    save: Optional[str] = None,
):
    """Line chart of one variable over time for up to 8 countries.

    per_capita : divide by population (e.g. rgdpe -> real GDP per person, US$).
    index_to   : rebase every country to 100 in this year, to compare growth.
    log        : log scale on the y axis.
    save       : file name to save the chart to (.png, .pdf, .svg).
    Returns the matplotlib Axes so you can adjust it further.
    """
    plt = _plt()
    if isinstance(countries, str):
        countries = [countries]
    if len(countries) > len(SERIES):
        raise PWTError(f"Plot at most {len(SERIES)} countries at once; split them into groups.")

    df = _values(variable, countries, years, version, path, per_capita)
    wide = df.pivot(index="year", columns="countrycode", values=variable).sort_index()
    names = df.drop_duplicates("countrycode").set_index("countrycode")["country"]
    order = [c for c in (s.upper() for s in countries) if c in wide.columns]
    order += [c for c in wide.columns if c not in order]  # names given instead of codes

    if index_to is not None:
        if index_to not in wide.index:
            raise PWTError(f"Year {index_to} is not in the selected range.")
        wide = wide.div(wide.loc[index_to]).mul(100)

    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5 + 0.35 * math.ceil(len(order) / 4)), dpi=110)
    _style(ax)
    ends = []  # (label, x, y) for direct labels at the line ends
    for i, code in enumerate(order):
        s = wide[code].dropna()
        ax.plot(s.index.astype(int), s.values, color=SERIES[i], linewidth=2,
                label=names.get(code, code), solid_capstyle="round")
        if len(order) <= 4 and not s.empty:
            ends.append((names.get(code, code), s.index[-1], s.values[-1]))
            ax.plot([s.index[-1]], [s.values[-1]], "o", ms=5, color=SERIES[i],
                    markeredgecolor="white", markeredgewidth=1.5)

    if log:
        ax.set_yscale("log")
    if index_to is not None:
        ax.axhline(100, color=INK_2, linewidth=0.8, linestyle="--")
    ax.yaxis.set_major_formatter(plt.matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}".rstrip("0").rstrip(".")))
    ax.margins(x=0.02)
    first, last = int(wide.index.min()), int(wide.index.max())
    if len(order) <= 4:
        ax.set_xlim(right=last + (last - first) * 0.15)
    ax.xaxis.set_major_locator(plt.matplotlib.ticker.MaxNLocator(integer=True, steps=[1, 2, 5, 10]))
    ax.set_xticks([t for t in ax.get_xticks() if first - 1 <= t <= last])

    label = _label(variable, version, path, per_capita, index_to)
    rows = math.ceil(len(order) / 4) if len(order) >= 2 else 0
    ax.set_title(title or label, loc="left", fontsize=12, color=INK, pad=8 + 18 * rows, wrap=True)
    if len(order) >= 2:
        ax.legend(frameon=False, fontsize=9, labelcolor=INK_2, ncol=min(len(order), 4),
                  loc="lower left", bbox_to_anchor=(0, 1.0), borderaxespad=0.2,
                  handlelength=1.5)
    src = "Penn World Table" if path else f"Penn World Table {version}"
    ax.figure.text(0.01, 0.01, f"Source: {src} (www.ggdc.net/pwt)", fontsize=8, color=INK_2)
    ax.figure.tight_layout(rect=(0, 0.03, 1, 1))
    _place_end_labels(ax, ends)  # after layout, so pixel spacing is final
    if save:
        ax.figure.savefig(save, bbox_inches="tight")
    return ax


def bar(
    variable: str,
    year: int,
    countries: Optional[Iterable[str]] = None,
    top: int = 15,
    version: str = DEFAULT_VERSION,
    per_capita: bool = False,
    highlight: Optional[str] = None,
    title: Optional[str] = None,
    path=None,
    ax=None,
    save: Optional[str] = None,
):
    """Horizontal bar chart ranking countries on one variable in one year.

    countries : the countries to compare (default: the `top` highest values).
    highlight : a country code to colour differently, e.g. "ZMB".
    """
    plt = _plt()
    df = _values(variable, countries, year, version, path, per_capita).dropna(subset=[variable])
    if df.empty:
        raise PWTError(f"No data for {variable} in {year}.")
    df = df.sort_values(variable, ascending=False)
    if countries is None:
        df = df.head(top)
    df = df.iloc[::-1]

    if ax is None:
        _, ax = plt.subplots(figsize=(8, max(2.5, 0.38 * len(df) + 1.2)), dpi=110)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    hl = (highlight or "").upper()
    colors = [SERIES[1] if c == hl else SERIES[0] for c in df["countrycode"]]
    ax.barh(df["country"], df[variable], color=colors, height=0.7,
            edgecolor="white", linewidth=1)
    for y, v in enumerate(df[variable]):
        ax.annotate(f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}", (v, y),
                    xytext=(4, 0), textcoords="offset points", va="center",
                    fontsize=8, color=INK_2)
    ax.tick_params(axis="y", colors=INK)
    ax.spines["bottom"].set_visible(False)

    label = _label(variable, version, path, per_capita, None)
    ax.set_title(title or f"{label}, {year}", loc="left", fontsize=12, color=INK, wrap=True)
    src = "Penn World Table" if path else f"Penn World Table {version}"
    ax.figure.text(0.01, 0.01, f"Source: {src} (www.ggdc.net/pwt)", fontsize=8, color=INK_2)
    ax.figure.tight_layout(rect=(0, 0.03, 1, 1))
    if save:
        ax.figure.savefig(save, bbox_inches="tight")
    return ax
