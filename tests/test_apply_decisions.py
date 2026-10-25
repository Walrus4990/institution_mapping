"""Synthetic test of scripts/apply_decisions.py: 12 made-up decisions, one per case the applier must handle.
Usage: python3 -I tests/test_apply_decisions.py RUN_OUT_DIR ROR_DIR   (RUN_OUT_DIR = output folder of a run)
Works on copies in a temporary folder; nothing of the run or the scripts is changed."""
import os, shutil, subprocess, sys, tempfile
import pandas as pd
RUN, ROR = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__)); SCR = os.path.join(HERE, "..", "scripts")
tmp = tempfile.mkdtemp(); s = os.path.join(tmp, "scripts"); shutil.copytree(SCR, s)
L = pd.read_csv(f"{s}/ledger.csv", keep_default_na=False, dtype=str)
L = L[L.batch != "decisions"]          # test on its own decisions only
def row(id_, **kw):
    r = {c: "" for c in L.columns}; r.update(id=id_, batch="decisions", date="2026-10-18"); r.update(kw); return r
T = [row("T01", raw_institution="Acasus", country="NG", target="LOCAL", name="Acasus", org_country="NG", source="https://acasus.com", rationale_type="source", rationale="https://acasus.com"),
     row("T02", raw_institution="Adrita", country="BD", target="NS", rationale_type="none recorded"),
     row("T03", raw_institution="21September University for Medicine and Applied Sciences", country="YE", target="05b8hjk91", rationale_type="source", rationale="x"),
     row("T04", raw_institution="21September University for Medicine and Applied Sciences", country="YE", target="05b8hjk91", extra="override", name="Test name", rationale_type="client decision", rationale="client: test"),
     row("T05", raw_institution="ABI", country="NG", target="04snhqa82", rationale_type="source", rationale="test"),
     row("T06", raw_institution="ABI", country="NG", target="00ma0mg56", rationale_type="source", rationale="test"),
     row("T07", raw_institution="ADEOYE FARMS", country="NG", target="LOCAL", name="Mwai Kibaki Referral Hospital", org_country="KE", rationale_type="source", rationale="test"),
     row("T08", raw_institution="Adullam Development Research Centre", country="NG", target="LOCAL", name="National University, Bangladesh", org_country="BD", rationale_type="source", rationale="test"),
     row("T09", raw_institution="No such answer", country="NG", target="NS", rationale_type="rule", rationale="4.2"),
     row("T10", raw_institution="AEM GUINEA", country="GN", target="TH:04snhqa82", rationale_type="rule", rationale="test"),
     row("T11", raw_institution="AEMC benin", country="BJ", target="UNC", note="searched: several candidates", rationale_type="searched, not found", rationale="several"),
     row("T12", raw_institution="Advanced Material Solutions", country="GB", target="TYPE:COMPANY_OR_NGO", rationale_type="rule", rationale="4.3")]
pd.concat([L, pd.DataFrame(T)]).to_csv(f"{s}/ledger.csv", index=False)
out = os.path.join(tmp, "out.csv")
subprocess.run([sys.executable, "-I", f"{s}/apply_decisions.py", f"{RUN}/mapping_v19b.csv", ROR, s, out], check=True)
rep = pd.read_csv(out.replace(".csv", "_decisions_report.csv"), keep_default_na=False, dtype=str).set_index("id")
m = pd.read_csv(out, keep_default_na=False, dtype=str).set_index(["raw_institution", "country"])
expect = {"T01": "applied", "T02": "refused", "T03": "refused", "T04": "applied", "T05": "applied", "T06": "refused", "T07": "applied",
          "T08": "applied", "T09": "not in this input", "T10": "refused", "T11": "applied", "T12": "applied"}
bad = {k: (rep.at[k, "result"], v) for k, v in expect.items() if rep.at[k, "result"] != v}
g = lambda raw, cc, col: m.at[(raw, cc), col]
checks = {"T01 new LOCAL ID": g("Acasus", "NG", "id_kind") == "LOCAL" and g("Acasus", "NG", "institution_id") > "LOCAL-0614",
          "T07 reuses LOCAL-0044": g("ADEOYE FARMS", "NG", "institution_id") == "LOCAL-0044",
          "T08 retired LOCAL -> its ROR record": g("Adullam Development Research Centre", "NG", "institution_id") == "045p37n96",
          "T11 stays uncoded": g("AEMC benin", "BJ", "status") == "uncoded",
          "T12 type only": g("Advanced Material Solutions", "GB", "org_type") == "COMPANY_OR_NGO" and g("Advanced Material Solutions", "GB", "institution_id") == ""}
fails = [k for k, ok in checks.items() if not ok]
shutil.rmtree(tmp)
print("results:", "OK" if not bad else bad, "| outcomes:", "OK" if not fails else fails)
sys.exit(1 if bad or fails else 0)
