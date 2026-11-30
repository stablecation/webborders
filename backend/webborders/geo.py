import json
from pathlib import Path

# Derived from Natural Earth admin-0 (public domain). Regenerate with scripts/build_geo_data.py.
_DATA = json.loads((Path(__file__).parent / "data" / "countries.json").read_text(encoding="utf-8"))
COUNTRIES: dict[str, dict] = {c["code"]: c for c in _DATA}


def is_country(code: str) -> bool:
    return code in COUNTRIES


def country_name(code: str) -> str:
    entry = COUNTRIES.get(code)
    return entry["name"] if entry else code
