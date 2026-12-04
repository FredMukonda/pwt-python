"""pwt — the Penn World Table in Python.

    >>> import pwt
    >>> df = pwt.load()                                  # PWT 11.0, downloaded once
    >>> zm = pwt.load(countries="ZMB", columns=["rgdpe", "pop"], years=(2000, 2023))
    >>> pwt.describe("rgdpe")
    >>> old = pwt.load(version="10.0")                   # bundled, no internet needed
    >>> pwt.plot("rgdpe", ["ZMB", "MWI"], per_capita=True)  # needs matplotlib

Data: Feenstra, Inklaar and Timmer (2015), www.ggdc.net/pwt (CC BY 4.0).
Builds on the earlier ``pwtdata`` package by Tetsu Haruyama (MIT).
"""

from ._sources import DEFAULT_VERSION, RELEASES
from .core import (
    PWTError,
    cache_dir,
    citation,
    clear_cache,
    countries,
    describe,
    download,
    load,
    read_file,
    versions,
    wide,
)
from .plot import bar, plot

__version__ = "0.4.0"

__all__ = [
    "load",
    "describe",
    "countries",
    "wide",
    "plot",
    "bar",
    "download",
    "read_file",
    "versions",
    "citation",
    "cache_dir",
    "clear_cache",
    "PWTError",
    "DEFAULT_VERSION",
    "RELEASES",
]
