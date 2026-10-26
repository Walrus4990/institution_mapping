"""Command line: python -m institution_mapping {build-input, run, release} (see README.md, "Running")."""

import argparse
import datetime
import shutil
from pathlib import Path

from . import build_input, pipeline


def release(out_dir, date):
    """Copy a run's results into the repository: the LOCAL register (IDs issued by the run become permanent,
    rulebook 7.5), the workbook (output/ holds only the latest one) and the regression reference (tests/reference/)."""
    out = pipeline.Run(None, None, Path(out_dir).resolve())
    for old in (pipeline.REPO / "output").glob("institution_mapping_*.xlsx"):
        old.unlink()  # one deliverable: the previous version is in the git history
    workbook = out.o("institution_mapping_final.xlsx")
    targets = [
        (out.r("local_ids.csv"), pipeline.RULES / "local_ids.csv"),
        (workbook, pipeline.REPO / "output" / f"institution_mapping_{date}.xlsx"),
        (workbook, pipeline.REPO / "tests" / "reference" / "reference_output.xlsx"),
    ]
    for src, dst in targets:
        shutil.copyfile(src, dst)
        print("copied", src, "->", dst.relative_to(pipeline.REPO))


def main(argv=None):
    """Parse the command line and run the command."""
    p = argparse.ArgumentParser(prog="python -m institution_mapping", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build-input", help="build raw.csv from data/raw/ (keep it outside the repository)")
    b.add_argument("ror_dir")
    b.add_argument("out_csv")
    b.add_argument("extra", nargs="*", help="extra input rows, e.g. data/raw/extra_rows_v23.csv")
    r = sub.add_parser("run", help="run the mapping: IN_DIR/raw.csv + ROR_DIR -> OUT_DIR")
    r.add_argument("in_dir")
    r.add_argument("ror_dir")
    r.add_argument("out_dir")
    r.add_argument("--from-stage", help="re-run from this stage on, reusing OUT_DIR/work (e.g. apply_decisions)")
    s = sub.add_parser("release", help="copy a run's register, workbook and reference into the repository")
    s.add_argument("out_dir")
    s.add_argument("--date", default=datetime.date.today().isoformat())
    a = p.parse_args(argv)
    if a.command == "build-input":
        build_input.build(a.ror_dir, a.out_csv, a.extra)
    elif a.command == "run":
        stages = pipeline.STAGES[pipeline.STAGES.index(a.from_stage) :] if a.from_stage else None
        pipeline.run(a.in_dir, a.ror_dir, a.out_dir, stages=stages)
    else:
        release(a.out_dir, a.date)


if __name__ == "__main__":
    main()
