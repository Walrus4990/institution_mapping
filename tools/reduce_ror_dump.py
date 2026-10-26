#!/usr/bin/env python3
"""
Shrink the ROR v2 data dump to what the institution-mapping task needs.

Reads  v2.14-2026-10-06-ror-data.csv  (the schema_v2 CSV from Zenodo) from the
same folder as this script and writes, into that same folder:

  ror_orgs.csv   one row per organization:
                 ror_id, display_name, status, types, country, country_code,
                 city, domains, website, parent_ids, successor_ids
  ror_names.csv  one row per name: ror_id, name, name_kind
                 (display / label / alias / acronym), language prefix removed
  ror_small.zip  both files compressed together. Attach this zip.

Kept: active organizations, plus inactive/withdrawn ones that name a successor
(used only to redirect old names). All countries are kept, because users come
from outside Asia and Africa too.

Usage:  python3 tools/reduce_ror_dump.py   (with the dump next to it; copy ror_small.zip to coding/registries/ror/)
"""

import csv
import os
import re
import sys
import zipfile

INPUT_NAME = "v2.14-2026-10-06-ror-data.csv"

# Optional size controls. Leave as None to keep everything.
# KEEP_TYPES example:    {"education", "healthcare", "facility", "government", "nonprofit", "funder"}
# KEEP_COUNTRIES example: {"NG", "PK", "IN", "KE", "GH", "ET", "UG", "TZ", "NO", "GB"}
KEEP_TYPES = None
KEEP_COUNTRIES = None

COLS = {
    "id": "id",
    "status": "status",
    "types": "types",
    "display": "names.types.ror_display",
    "label": "names.types.label",
    "alias": "names.types.alias",
    "acronym": "names.types.acronym",
    "country": "locations.geonames_details.country_name",
    "country_code": "locations.geonames_details.country_code",
    "city": "locations.geonames_details.name",
    "domains": "domains",
    "website": "links.type.website",
    "relationships": "relationships",
}

LANG_PREFIX = re.compile(r"^\s*(no_lang_code|[a-z]{2,3}(?:[_-][A-Za-z]+)*)\s*:\s+")
ROR_URL = re.compile(r"https?://ror\.org/([0-9a-z]{9})")
REL_TYPES = ("parent", "child", "related", "successor", "predecessor")


def split_multi(value):
    """Split a multi-value cell on ';' and trim each part."""
    return [v.strip() for v in (value or "").split(";") if v.strip()]


def first(value):
    parts = split_multi(value)
    return parts[0] if parts else ""


def clean_name(value):
    return LANG_PREFIX.sub("", value).strip()


def short_id(url):
    m = ROR_URL.search(url or "")
    return m.group(1) if m else (url or "").strip()[-9:]


def relations(cell):
    """Return {relation_type: [ror_id, ...]} from the relationships cell.

    Tolerant of both 'type: url' and 'url (type)' layouts: each ROR URL is
    assigned to the nearest relation word written before it.
    """
    out = {t: [] for t in REL_TYPES}
    text = cell or ""
    word_re = re.compile(r"\b(" + "|".join(REL_TYPES) + r")\b", re.I)
    last_type = None
    pos = 0
    for m in ROR_URL.finditer(text):
        words = word_re.findall(text[pos : m.start()])
        if words:
            last_type = words[-1].lower()
        else:
            # try a type written right after the URL, e.g. 'url (parent)'
            after = word_re.match(text[m.end() :].lstrip(" (:-"))
            if after:
                last_type = after.group(1).lower()
        if last_type:
            out[last_type].append(m.group(1))
        pos = m.end()
    return out


folder = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(folder, INPUT_NAME)
orgs_path = os.path.join(folder, "ror_orgs.csv")
names_path = os.path.join(folder, "ror_names.csv")
zip_path = os.path.join(folder, "ror_small.zip")
csv.field_size_limit(2**31 - 1)

if not os.path.exists(src):
    sys.exit(f"Can't find {INPUT_NAME} next to this script.")

with open(src, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    missing = [c for c in COLS.values() if c not in reader.fieldnames]
    if missing:
        sys.exit("Missing columns: " + ", ".join(missing))
    rows_in = list(reader)

print(f"Read {len(rows_in)} records.")
print("Sample relationships cells (to check the format):")
for r in [r for r in rows_in if r[COLS["relationships"]]][:3]:
    print("  " + r[COLS["relationships"]][:160])
print()

orgs, names = [], []
counts = {"active": 0, "inactive_with_successor": 0}
for r in rows_in:
    status = r[COLS["status"]].strip()
    types = split_multi(r[COLS["types"]].replace(",", ";"))
    cc = first(r[COLS["country_code"]])
    rel = relations(r[COLS["relationships"]])

    if status == "active":
        counts["active"] += 1
    elif rel["successor"]:
        counts["inactive_with_successor"] += 1
    else:
        continue
    if KEEP_TYPES and not (set(types) & KEEP_TYPES):
        continue
    if KEEP_COUNTRIES and cc not in KEEP_COUNTRIES:
        continue

    rid = short_id(r[COLS["id"]])
    display = clean_name(first(r[COLS["display"]]))
    orgs.append(
        {
            "ror_id": rid,
            "display_name": display,
            "status": status,
            "types": ";".join(types),
            "country": first(r[COLS["country"]]),
            "country_code": cc,
            "city": first(r[COLS["city"]]),
            "domains": ";".join(split_multi(r[COLS["domains"]])),
            "website": first(r[COLS["website"]]),
            "parent_ids": ";".join(rel["parent"]),
            "successor_ids": ";".join(rel["successor"]),
        }
    )
    seen = set()
    for kind in ("display", "label", "alias", "acronym"):
        for n in split_multi(r[COLS[kind]]):
            n = clean_name(n)
            if n and (n, kind) not in seen:
                seen.add((n, kind))
                names.append({"ror_id": rid, "name": n, "name_kind": kind})

orgs.sort(key=lambda x: (x["country"], x["display_name"]))
with open(orgs_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(orgs[0].keys()))
    w.writeheader()
    w.writerows(orgs)
with open(names_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["ror_id", "name", "name_kind"])
    w.writeheader()
    w.writerows(names)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(orgs_path, "ror_orgs.csv")
    z.write(names_path, "ror_names.csv")


def mb(p):
    return os.path.getsize(p) / 1e6


print(
    f"Kept {len(orgs)} organizations "
    f"({counts['active']} active, {counts['inactive_with_successor']} inactive with a successor, "
    f"before any type/country filter) and {len(names)} names."
)
print(f"ror_orgs.csv  {mb(orgs_path):.1f} MB")
print(f"ror_names.csv {mb(names_path):.1f} MB")
print(f"ror_small.zip {mb(zip_path):.1f} MB  <- attach this one")
