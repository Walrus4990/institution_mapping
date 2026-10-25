"""Test of rulebook step 0 (personal data) with made-up answers: what must be removed and what must stay.
Usage: python3 -I tests/test_personal_data.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import common
PD = json.load(open(os.path.join(HERE, "..", "scripts", "settings.json"), encoding="utf-8"))["personal_data"]
REMOVE = {"jane.doe@example.org": "email", "Works at uni, contact j.doe@uni.ac.ke": "email",
          "+254 712 345 678": "number", "0712-345678": "number", "123456": "number", "(01) 234 5678": "number",
          "AB1234567": "document", "X123456": "document"}
KEEP = ["21 September University", "461 NAF Hospital", "REG/PWF/OO1", "MRC@LSHTM", "University of Ghana",
        "Punjab Agricultural University, Ludhiana, 141004, India", "12345", "ABCD123456", "COVID-19 unit 2020"]
bad = [f"not removed: {s!r}" for s, k in REMOVE.items() if common.personal_data(s, PD) != k]
bad += [f"removed by mistake: {s!r}" for s in KEEP if common.personal_data(s, PD)]
print("\n".join(bad) or f"OK: {len(REMOVE)} removed, {len(KEEP)} kept")
sys.exit(1 if bad else 0)
