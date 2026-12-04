# pwt — the Penn World Table in Python

A small package that gives you the [Penn World Table](https://www.rug.nl/ggdc/productivity/pwt/)
as a pandas DataFrame. It picks up from the abandoned
[`pwtdata`](https://github.com/spring-haru/pwtdata) package (PWT 10.0) and adds PWT 11.0.

| Version | Coverage | How you get it |
|---|---|---|
| **11.0** (default) | 185 countries, 1950–2023 | Downloaded once from Dataverse, then cached |
| 10.0 | 183 countries, 1950–2019 | Bundled in the package, works offline |

## Install

```bash
pip install pwt-python            # or, with charts:  pip install "pwt-python[plot]"
```

Latest development version straight from GitHub:
`pip install git+https://github.com/FredMukonda/pwt-python.git`

Then `import pwt` works from any folder, and the `pwt` command is available in the terminal
(for example `pwt show ZMB --vars rgdpe pop`).

To update later: `pip install --upgrade pwt-python`

## Run it from the folder (no install)

```bash
cd pwt-python
pip install pandas openpyxl matplotlib   # matplotlib only for charts
python -m pwt info                 # releases, cache folder, citation
python -m pwt show ZMB KEN --vars rgdpe pop --years 2015 2023
```

In Python, start the interpreter or notebook **inside this folder** and:

```python
import pwt

df = pwt.load()                       # all of PWT 11.0 (the first call downloads it)
zm = pwt.load(countries="ZMB", columns=["rgdpe", "rgdpna", "pop", "emp", "hc"],
              years=(2000, 2023))
pwt.describe("rgdpna")                # definition of one variable
pwt.describe()                        # all definitions as a DataFrame
pwt.countries()                       # codes, names, first/last year
gdp = pwt.wide("rgdpe", countries=["ZMB", "MWI", "TZA"])  # years x countries
old = pwt.load(version="10.0")        # bundled data, no internet
```

To use it from anywhere, install it in editable mode: `pip install -e .`

## Charts

Needs matplotlib (`pip install matplotlib`).

```python
pwt.plot("rgdpe", ["ZMB", "MWI", "TZA", "ZWE"], per_capita=True)   # real GDP per person
pwt.plot("rgdpna", ["ZMB", "KEN", "MOZ"], index_to=2000, years=(2000, 2023))  # growth since 2000
pwt.plot("pop", "ZMB", log=True)
pwt.bar("hc", 2023, countries=["ZMB", "MWI", "TZA", "ZWE", "MOZ"], highlight="ZMB")
pwt.bar("rgdpe", 2023, per_capita=True, top=20)                    # top 20 countries
pwt.plot("rgdpe", ["ZMB", "KEN"], save="zambia_kenya.png")          # save to file
```

`plot` draws up to 8 countries, colour-blind-safe and in a fixed order. Both functions
return the matplotlib Axes, so you can change it further. In a plain script, add
`import matplotlib.pyplot as plt; plt.show()` to open the window.

## Options for `pwt.load`

| Argument | Example | Meaning |
|---|---|---|
| `version` | `"11.0"`, `"10.0"` | Which release |
| `columns` | `["rgdpe", "pop"]` | Variables to keep (identifiers always kept) |
| `countries` | `"ZMB"`, `["Zambia", "KEN"]` | ISO3 codes or names, any case |
| `years` | `2019`, `(1990, 2023)`, `[2000, 2010]` | One year, inclusive range, or list |
| `path` | `"pwt110.dta"` | Read a file you downloaded yourself (.dta, .xlsx, .csv) |
| `refresh` | `True` | Download again |
| `offline` | `True` | Never touch the network |

`pwt.load(description=True)` still works as in the old package.

## No internet, or a firewall blocks Dataverse?

Download `pwt110.dta` or `pwt110.xlsx` from the PWT page in a browser, then either

```python
df = pwt.load(path="~/Downloads/pwt110.xlsx")
```

or copy it into the cache folder (shown by `python -m pwt info`; change it with the
`PWT_DATA_DIR` environment variable) and `pwt.load()` will find it.

## Command line

```bash
python -m pwt download --version 11.0           # fetch into the cache
python -m pwt describe rgdpe
python -m pwt countries
python -m pwt export zambia.csv --countries ZMB --years 1990 2023
python -m pwt export sadc.xlsx --countries ZMB ZWE MWI MOZ BWA NAM ZAF
```

## Tests

```bash
pip install pytest
python -m pytest -q
```

The tests run offline against the bundled 10.0 data and small fake 11.0-style files.

## Adding a new PWT release

Add an entry to `RELEASES` in `pwt/_sources.py` with the Dataverse download links from the
PWT page. Variable definitions are read from the file itself.

## Citation and licences

Please cite: Feenstra, Robert C., Robert Inklaar and Marcel P. Timmer (2015),
"The Next Generation of the Penn World Table", *American Economic Review*, 105(10),
3150–3182, available at www.ggdc.net/pwt. Check the PWT page for the data licence.

Code: MIT. The bundled 10.0 data and variable list come from `pwtdata` by Tetsu Haruyama (MIT).
