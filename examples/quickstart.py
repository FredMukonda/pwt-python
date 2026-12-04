"""Quick tour. Run from the project folder:  python examples/quickstart.py [10.0]"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # run without installing

import pwt

version = sys.argv[1] if len(sys.argv) > 1 else pwt.DEFAULT_VERSION
print(pwt.versions().to_string(index=False), "\n")

zm = pwt.load(version, countries="ZMB", columns=["rgdpe", "pop", "emp", "hc"])
zm["gdp_per_capita"] = zm["rgdpe"] / zm["pop"]          # US$ per person (PPP)
print(zm.tail(10).to_string(index=False), "\n")

print("rgdpe:", pwt.describe("rgdpe", version=version), "\n")

region = pwt.wide("rgdpe", version, countries=["ZMB", "MWI", "TZA", "ZWE", "MOZ"])
pop = pwt.wide("pop", version, countries=["ZMB", "MWI", "TZA", "ZWE", "MOZ"])
print("GDP per capita, last 5 years:")
print((region / pop).tail(5).round(0))
