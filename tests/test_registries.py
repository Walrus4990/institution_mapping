"""Rules 1.4 and 7.6 on made-up data: the published mapping carries answers forward, and LOCAL names code answers."""

import pandas as pd

from institution_mapping import build_input
from institution_mapping.core.register import Register
from institution_mapping.stages.apply_decisions import code_local_names

REGISTER = pd.DataFrame(
    [
        ["LOCAL-0001", "Mater Hospital", "mater hospital", "Mater Misericordiae Hospital", "KE", "active", "", "", "x"],
        ["LOCAL-0002", "Global Network", "global network", "", "", "active", "", "", "x"],
        ["LOCAL-0003", "Old School", "old school", "", "KE", "retired", "LOCAL-0001", "dup", "x"],
    ],
    columns=Register.COLS,
)


def register(tmp_path):
    path = tmp_path / "local_ids.csv"
    REGISTER.to_csv(path, index=False)
    return Register(path)


def mapping(rows):
    cols = [
        "raw_institution",
        "country",
        "institution_id",
        "id_kind",
        "ror_url",
        "canonical_name",
        "org_type",
        "status",
        "rule",
        "rule_code",
        "evidence_text",
        "decision_applied",
    ]
    return pd.DataFrame([dict(dict.fromkeys(cols, ""), **r) for r in rows], columns=cols)


def test_names_in(tmp_path):
    names = register(tmp_path).names_in("KE")
    assert names["mater misericordiae hospital"] == {"LOCAL-0001"}  # a former name counts
    assert names["global network"] == {"LOCAL-0002"}  # an international ID counts in every country
    assert "old school" not in names  # retired IDs do not


def test_code_local_names(tmp_path):
    m = mapping(
        [
            dict(raw_institution="Mater Misericordiae Hospital", country="KE", status="uncoded"),
            dict(raw_institution="Mater Misericordiae Hospital", country="UG", status="uncoded"),
            dict(raw_institution="Global Network", country="NG", status="uncoded", decision_applied="D00001"),
        ]
    )
    assert code_local_names(m, register(tmp_path), {}) == 1
    assert m.at[0, "institution_id"] == "LOCAL-0001" and m.at[0, "status"] == "final"
    assert m.at[1, "institution_id"] == ""  # another country
    assert m.at[2, "institution_id"] == ""  # a person decided this row: the decision wins


def test_published_answers_are_carried_forward(tmp_path, monkeypatch):
    out = tmp_path / "output"
    out.mkdir()
    pd.DataFrame(
        {"raw_institution": ["Kept Org", "In Export"], "country": ["KE", "KE"], "learners": ["2", "5"]}
    ).to_excel(out / "institution_mapping_2026-01-01.xlsx", sheet_name="mapping", index=False)
    monkeypatch.setattr(build_input, "OUTPUT", out)
    carried = build_input.published_answers({("In Export", "KE")})
    assert carried[0]["raw institution"].tolist() == ["Kept Org"]
    assert carried[0].learners.tolist() == ["2"]


def test_remove_decision(tmp_path, monkeypatch):
    coding = tmp_path / "coding"
    coding.mkdir()
    pd.DataFrame(
        {
            "batch": ["decisions", "decisions", "review_16oct"],
            "raw_institution": ["A ", "B", "C"],
            "country": ["KE", "KE", "KE"],
            "target": ["REMOVE", "NS", "REMOVE"],
        }
    ).to_csv(coding / "decisions.csv", index=False)
    monkeypatch.setattr(build_input, "CODING", coding)
    assert build_input.removed_answers() == {("A", "KE")}
