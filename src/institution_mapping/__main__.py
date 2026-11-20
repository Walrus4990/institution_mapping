"""Command line: python -m institution_mapping {build-input, run, release, code-sheet} (see README.md)."""

import argparse
import datetime
import shutil
import tempfile
from pathlib import Path

from . import build_input, code_sheet, pipeline


def release(out_dir, date):
    """Copy a run's results into the repository: the LOCAL register (IDs issued by the run become permanent,
    rulebook 7.5), the workbook (output/ holds only the latest one) and the regression reference (tests/reference/).
    Older pipeline batches leave input/: their answers are carried forward by the published mapping."""
    out = pipeline.Run(None, None, Path(out_dir).resolve())
    for old in (pipeline.REPO / "output").glob("institution_mapping_*.xlsx"):
        old.unlink()  # one deliverable: the previous version is in the git history
    for old in sorted(pipeline.INPUT.glob("unmapped_institutions_*.xlsx"))[:-1]:
        old.unlink()  # its answers are in the published mapping now; the file is in the git history
        print("removed", old.relative_to(pipeline.REPO))
    workbook = out.o("institution_mapping_final.xlsx")
    targets = [
        (out.registry("local_ids.csv"), pipeline.REGISTRIES / "local_ids.csv"),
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
    b = sub.add_parser(
        "build-input", help="only build raw.csv from input/ and output/ (keep it outside the repository)"
    )
    b.add_argument("out_csv")
    b.add_argument(
        "--ror", help="unzipped ROR snapshot (default: unzip coding/registries/ror/ into a temporary folder)"
    )
    r = sub.add_parser("run", help="run the mapping into OUT_DIR (input built from input/ and output/)")
    r.add_argument("out_dir")
    r.add_argument("--input", help="a folder holding raw.csv to use instead of building it")
    r.add_argument("--ror", help="an unzipped ROR snapshot to use instead of coding/registries/ror/")
    r.add_argument("--from-stage", help="re-run from this stage on, reusing OUT_DIR/work (e.g. apply_decisions)")
    s = sub.add_parser("release", help="copy a run's register, workbook and reference into the repository")
    s.add_argument("out_dir")
    s.add_argument("--date", default=datetime.date.today().isoformat())
    c = sub.add_parser(
        "code-sheet",
        help="client path (rulebook 11): check a spreadsheet and add canonical_name, institution_id, norhed and "
        "coding_status from the published mapping; the log beside the outputs says what was found",
    )
    c.add_argument("file", help="the client's .xlsx or .csv file")
    c.add_argument("--column", required=True, help="header of the column with the institution as typed")
    c.add_argument("--country-column", help="header of the column with the country (two-letter code or name)")
    c.add_argument("--sheet", help="sheet name (default: the first sheet)")
    c.add_argument("--header-row", type=int, default=1, help="row that holds the headers (default 1)")
    c.add_argument("--out-dir", help="folder for the outputs and the log (default: the file's folder)")
    c.add_argument("--check-only", action="store_true", help="only check the file and write the log")
    a = p.parse_args(argv)
    if a.command == "build-input":
        with tempfile.TemporaryDirectory() as tmp:
            ror = a.ror or tmp
            if not a.ror:
                pipeline.unzip_ror(ror)
            build_input.build(ror, a.out_csv)
    elif a.command == "run":
        stages = pipeline.STAGES[pipeline.STAGES.index(a.from_stage) :] if a.from_stage else None
        pipeline.run(a.out_dir, in_dir=a.input, ror_dir=a.ror, stages=stages)
    elif a.command == "code-sheet":
        raise SystemExit(
            code_sheet.run(
                a.file, a.column, a.country_column, a.sheet, a.header_row, a.out_dir, check_only=a.check_only
            )
        )
    else:
        release(a.out_dir, a.date)


if __name__ == "__main__":
    main()
