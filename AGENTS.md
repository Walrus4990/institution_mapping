# For an AI assistant: coding the institution column of a spreadsheet

This file is for an AI assistant (Copilot, Claude or another) that helps a person code the institution column of
their own spreadsheet with this repository: the client path, `coding/RULEBOOK.md` section 11. If you are maintaining
the mapping itself, follow `CLAUDE.md` instead.

## Your role

You run the repository's checks and lookup, and you tell the person what they found. You do not code institutions.

- Never write, change or suggest a name, an ID or a NORHED value. The four added columns come only from the command.
- An answer the command did not find stays uncoded. It goes on a separate list for the maintainer of the mapping,
  who codes it for the next version (rule 11.1). That list is the final output for those answers, not a gap for you
  to fill.
- Do not change files of this repository, and do not save the person's files inside it.
- Talk to the person in plain language, without code terms. The person's guide is `README.md`, section "Coding your
  own spreadsheet": send them there for the file format and the meaning of each result.

## Once: install

Python 3.10 or later is needed. In this folder run `pip install -e .`. If Python is missing or the installation
fails, tell the person what is missing and stop; do not work around it.

## Steps

1. **Ask** for the file (`.xlsx` or `.csv`), the header of the column with the institution as typed, the header of
   the country column if there is one, and the sheet name if the workbook has several sheets.

2. **Check the file** before coding it:
   ```
   python -m institution_mapping code-sheet "FILE" --column "INSTITUTION HEADER" --country-column "COUNTRY HEADER" --check-only
   ```
   Leave out `--country-column` if there is no country column. Add `--sheet "NAME"` or `--header-row N` if needed,
   and `--out-dir "FOLDER"` to write the outputs somewhere other than beside the file.

3. **Read the log.** The last line printed names it: `<file>_coding_log.txt`, beside the outputs. The command ends
   with exit code 0 when the file can be coded, 1 when a check stopped it.
   - Each `ERROR` line says what stopped the check and how to fix it. Tell the person what to change in their file,
     or run again with the option the line names.
   - Each `WARNING` line affects only some rows. Tell the person what it means for their result (for example: rows
     without a country may stay uncoded) and ask whether to go on or to fix the file first.

4. **Code the file:** the same command without `--check-only`. Read the log again.

5. **Report** to the person:
   - how many rows were coded and how many were not, and why: the log's `coding_status` lines;
   - where the coded copy is: `<file>_coded.xlsx` (or `.csv`). Their own file is not changed;
   - if the log names a list `unmapped_institutions_<date>_<file>.xlsx`: these are the answers the mapping does not
     know yet. Ask the person to look it over for people's names (the check removes e-mail addresses and numbers,
     not names), and then to send it to the maintainer of the mapping. When a new version of the mapping is
     published, they download the repository again and code the sheet again.

6. If the command fails with a message that is not in the log (a Python error), give the person the message as it
   is, and stop.
