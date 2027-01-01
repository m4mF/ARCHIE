"""The version users see: 0.54a = version 0.54, a for alpha (b = beta, 1.0 for the release). Standard library only.

This is the one place to raise it, for every build, together with the line "[ARCHIE] v..." at the end of the mod's
init.lua. build_package.py stops if they differ. Files up to 54 were called ARCHIE_CYBERVISION_MO2_v53.zip or ARCHIE_v54.zip.
"""

import re

VERSION = "0.80a"
SHAPE = r"v(\d+)(?:\.(\d+))?([a-z]?)"
FILES = {"full": re.compile(rf"Archie_{SHAPE}\.zip|ARCHIE_(?:CYBERVISION_MO2_)?v(\d+)\.zip"),
         "route": re.compile(rf"Archie_RouteOnly_{SHAPE}\.zip|ARCHIE_ROUTE_ONLY_v(\d+)\.zip")}


def number(text):
    """For comparing: "v54" and "v0.54a" are both 54, "v1.0" is 1000. 0 if there is no version in it."""
    match = re.search(SHAPE + r"(?![\w.])", text)
    if not match:
        return 0
    return int(match[1]) * 1000 + int(match[2]) if match[2] else int(match[1])


def shown(count):
    """An installed version, by its number. The state is only known for this one."""
    if count == number("v" + VERSION):
        return VERSION
    return f"{count // 1000}.{count % 1000:02}"


def file_name(edition="full"):
    return f"Archie_{'RouteOnly_' if edition == 'route' else ''}v{VERSION}.zip"


def of_file(name, edition="full"):
    """The number of a mod file of this edition, None for any other file."""
    return number(name.rpartition("_")[2].removesuffix(".zip")) if FILES[edition].fullmatch(name) else None
