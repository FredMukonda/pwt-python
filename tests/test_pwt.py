"""Offline tests. Run from the project folder:  python -m pytest -q"""

import pandas as pd
import pytest

import pwt


def test_bundled_loads():
    df = pwt.load(version="10.0")
    assert {"countrycode", "country", "year", "rgdpe", "pop"} <= set(df.columns)
    assert df["year"].min() == 1950 and df["year"].max() == 2019
    assert len(df) > 12000


def test_filters():
    df = pwt.load(version="10.0", countries=["zmb", "Kenya"], columns="rgdpe", years=(2000, 2010))
    assert set(df["countrycode"]) == {"ZMB", "KEN"}
    assert list(df.columns) == ["countrycode", "country", "currency_unit", "year", "rgdpe"]
    assert df["year"].between(2000, 2010).all() and len(df) == 22
    assert len(pwt.load(version="10.0", years=2019)) == pwt.load(version="10.0")["countrycode"].nunique()


def test_errors():
    with pytest.raises(pwt.PWTError):
        pwt.load(version="10.0", countries="XXX")
    with pytest.raises(pwt.PWTError):
        pwt.load(version="10.0", columns=["nope"])
    with pytest.raises(pwt.PWTError):
        pwt.load(version="9.9")


def test_describe_and_helpers():
    assert "Expenditure-side" in pwt.describe("rgdpe", version="10.0")
    assert len(pwt.describe(version="10.0")) == 52
    c = pwt.countries(version="10.0")
    assert "ZMB" in set(c["countrycode"])
    w = pwt.wide("pop", version="10.0", countries=["ZMB", "MWI"], years=(2015, 2019))
    assert w.shape == (5, 2)


def _fake(n=3):
    return pd.DataFrame({
        "countrycode": ["ZMB"] * n, "country": ["Zambia"] * n,
        "currency_unit": ["Kwacha"] * n, "year": list(range(2021, 2021 + n)),
        "rgdpe": [1.0, 2.0, 3.0][:n], "pop": [19.0, 19.5, 20.0][:n],
    })


def test_read_stata(tmp_path):
    f = tmp_path / "pwt110.dta"
    _fake().to_stata(f, write_index=False, version=118,
                     variable_labels={"rgdpe": "Expenditure-side real GDP"})
    df = pwt.load(path=f, columns=["rgdpe"], years=2022)
    assert df["rgdpe"].tolist() == [2.0]
    assert pwt.describe("rgdpe", path=f) == "Expenditure-side real GDP"


def test_read_excel(tmp_path):
    f = tmp_path / "pwt110.xlsx"
    legend = pd.DataFrame([["Variable name", "Variable definition"],
                           ["Real GDP", None],
                           ["rgdpe", "Expenditure-side real GDP"],
                           ["pop", "Population (in millions)"]])
    with pd.ExcelWriter(f) as xw:
        pd.DataFrame({"x": ["info"]}).to_excel(xw, sheet_name="Info", index=False)
        legend.to_excel(xw, sheet_name="Legend", index=False, header=False)
        _fake().to_excel(xw, sheet_name="Data", index=False)
    df = pwt.load(path=f)
    assert len(df) == 3
    d = pwt.describe(path=f)
    assert d.loc[d.variable == "pop", "group"].item() == "Real GDP"


def test_offline_without_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PWT_DATA_DIR", str(tmp_path))
    with pytest.raises(pwt.PWTError, match="offline"):
        pwt.load(version="11.0", offline=True)


def test_cli(capsys):
    from pwt.__main__ import main
    assert main(["show", "ZMB", "--vars", "rgdpe", "--years", "2018", "2019", "--version", "10.0"]) == 0
    assert "Zambia" in capsys.readouterr().out
    assert main(["info"]) == 0


def test_plots(tmp_path):
    pytest.importorskip("matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    ax = pwt.plot("rgdpe", ["ZMB", "MWI"], version="10.0", per_capita=True,
                  save=tmp_path / "line.png")
    assert len(ax.get_lines()) >= 2 and (tmp_path / "line.png").exists()
    assert "per person" in ax.get_title(loc="left") and "mil." not in ax.get_title(loc="left")
    ax = pwt.plot("rgdpna", ["ZMB", "KEN"], version="10.0", index_to=2000, years=(2000, 2019))
    assert "2000 = 100" in ax.get_title(loc="left")
    ax = pwt.bar("hc", 2019, countries=["ZMB", "MWI", "TZA"], version="10.0", highlight="ZMB")
    assert len(ax.patches) == 3
    with pytest.raises(pwt.PWTError):
        pwt.plot("pop", ["ZMB"] * 9, version="10.0")
