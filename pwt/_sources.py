"""Known Penn World Table releases and where to get them.

Download links come from the official PWT page at the Groningen Growth and
Development Centre: https://www.rug.nl/ggdc/productivity/pwt/
Add a new entry here when a new release comes out.
"""

DATAVERSE = "https://dataverse.nl/api/access/datafile/{}"

RELEASES = {
    "11.0": {
        "label": "PWT 11.0",
        "released": "2025-10-07",
        "coverage": "185 countries, 1950-2023",
        "doi": "https://doi.org/10.34894/FABVLR",
        "files": {
            "stata": DATAVERSE.format(554030),
            "excel": DATAVERSE.format(554105),
        },
        "stem": "pwt110",
    },
    "10.0": {
        "label": "PWT 10.0 (bundled, works offline)",
        "coverage": "183 countries, 1950-2019",
        "bundled": "pwt100.csv.bz2",
        "stem": "pwt100",
    },
}

DEFAULT_VERSION = "11.0"

CITATION = (
    "Feenstra, Robert C., Robert Inklaar and Marcel P. Timmer (2015), "
    '"The Next Generation of the Penn World Table", American Economic Review, '
    "105(10), 3150-3182. Available at www.ggdc.net/pwt"
)
