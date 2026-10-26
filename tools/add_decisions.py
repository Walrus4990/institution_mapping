"""Add review and web-search decisions to decisions.csv (batch `decisions`, rulebook step 7), from a short worksheet.
Usage: python tools/add_decisions.py GROUPS_CSV WORKSHEET ROR_DIR LEDGER_CSV DATE [--dry]
  GROUPS_CSV  output of group_uncoded.py with a `gid` column (row number)
  WORKSHEET   one decision per line, fields separated by " | ":
                 GIDS | TARGET | NAME | ORG_TYPE | ORG_COUNTRY | RATIONALE_TYPE | SOURCE | NOTE
              GIDS: one or more row numbers, "12,15" or "12-15", or "c<cluster>" for every row of that cluster
                    in the country of the first row named before it ("NG c31" is also accepted)
              TARGET, NAME, ORG_TYPE, ORG_COUNTRY: as in stages/apply_decisions.py (ROR id, TH:<id>, LOCAL, NS, NA,
                    TYPE:<org_type>, UNC); empty fields allowed
              RATIONALE_TYPE: source | rule | searched, not found | reason given
              Lines starting with # and empty lines are ignored.
Checks before anything is written: every row exists and is still undecided in the ledger; a ROR target is an active
record; a ROR record in another country needs 'rule 5.2' in the note, or is refused later by apply_decisions.py;
LOCAL and TH: need a name; every decision has a rationale type and a source or note.
The evidence written to the mapping is the note."""

import csv
import re
import sys
import pandas as pd

G, WS, ROR, LEDGER, DATE = sys.argv[1:6]
DRY = "--dry" in sys.argv
g = pd.read_csv(G, keep_default_na=False, dtype=str).set_index("gid")
o = pd.read_csv(f"{ROR}/ror_orgs.csv", keep_default_na=False, dtype=str).set_index("ror_id")
led = pd.read_csv(LEDGER, keep_default_na=False, dtype=str)
decided = set(zip(led[led.batch == "decisions"].raw_institution, led[led.batch == "decisions"].country))
next_id = max(int(x[1:]) for x in led.id) + 1
RT = {"source", "rule", "searched, not found", "reason given"}


def gids(spec, last_cc):
    out = []
    for part in [p.strip() for p in spec.split(",") if p.strip()]:
        mm = re.fullmatch(r"(?:([A-Z]{2}) )?c(\d+)", part)
        if mm:
            cc = mm.group(1) or last_cc
            out += list(g.index[(g.country == cc) & (g.cluster == mm.group(2))])
        elif "-" in part:
            a, b = part.split("-")
            out += [str(x) for x in range(int(a), int(b) + 1)]
        else:
            out.append(part)
    return out


rows, errors, seen, last_cc = [], [], set(), ""
with open(WS, encoding="utf-8") as fh:
    lines = fh.read().splitlines()
for ln, line in enumerate(lines, 1):
    line = line.rstrip("\n")
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    f = [x.strip() for x in line.split(" | ")]
    f += [""] * (8 - len(f))
    spec, target, name, otype, ocountry, rtype, source, note = f[:8]
    ids = gids(spec, last_cc)
    if not ids:
        errors.append(f"line {ln}: no rows for {spec!r}")
        continue
    for gid in ids:
        if gid not in g.index:
            errors.append(f"line {ln}: row {gid} not in the groups")
            continue
        r = g.loc[gid]
        last_cc = r.country
        key = (r.raw_institution, r.country)
        if key in decided or key in seen:
            errors.append(f"line {ln}: row {gid} already has a decision")
            continue
        seen.add(key)
        rid = target[3:] if target.startswith("TH:") else target
        if re.fullmatch(r"0[a-z0-9]{8}", rid):
            if rid not in o.index or o.at[rid, "status"] != "active":
                errors.append(f"line {ln}: {rid} is not an active ROR record")
                continue
            if r.country and o.at[rid, "country_code"] != r.country and "rule 5.2" not in note:
                errors.append(
                    f"line {ln}: row {gid}: ROR {rid} is in {o.at[rid, 'country_code']}, learner in {r.country} "
                    "(add 'rule 5.2: ...' to the note if allowed)"
                )
        elif not (target in ("LOCAL", "NS", "NA", "UNC") or target.startswith("TYPE:")):
            errors.append(f"line {ln}: unknown target {target!r}")
            continue
        if (target == "LOCAL" or target.startswith("TH:")) and not name:
            errors.append(f"line {ln}: {target} needs a name")
            continue
        if rtype not in RT:
            errors.append(f"line {ln}: rationale type {rtype!r}")
            continue
        if not (source or note):
            errors.append(f"line {ln}: no source or note")
            continue
        rows.append(
            dict(
                id=f"D{next_id:05d}",
                batch="decisions",
                raw_institution=r.raw_institution,
                country=r.country,
                clean="",
                target=target,
                ror_id=rid if re.fullmatch(r"0[a-z0-9]{8}", rid) else "",
                name=name,
                org_type=otype,
                org_country=ocountry,
                evidence="",
                source=source,
                note=note,
                extra="",
                date=DATE,
                rationale_type=rtype,
                rationale=note or source,
                rule_code="",
                evidence_text=note or source,
            )
        )
        next_id += 1
if errors:
    print("NOT WRITTEN:", len(errors), "errors")
    print("\n".join(errors[:60]))
    sys.exit(1)
print(
    "decisions:",
    len(rows),
    "| by target:",
    pd.Series([r["target"] if not re.fullmatch(r"(TH:)?0[a-z0-9]{8}", r["target"]) else "ROR" for r in rows])
    .value_counts()
    .to_dict(),
)
if not DRY:
    with open(LEDGER, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(led.columns), lineterminator="\n")
        for r in rows:
            w.writerow(r)
    print("written to", LEDGER)
