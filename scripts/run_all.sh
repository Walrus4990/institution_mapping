#!/bin/sh
# Full, repeatable run of the institution mapping.
# Usage: sh run_all.sh IN_DIR ROR_DIR OUT_DIR
#   IN_DIR  holds: raw.csv (all free-text sources: source, raw institution, country, learners), and optionally ret.xlsx (client's unmatched-universities list,
#           only for the unmatched_universities.xlsx report)
#   Every decision taken by hand (web searches, reviewer, client and human-review decisions) is in ledger.csv next to
#   this file, each with its rationale; the reviewed .ods, the checked v3 workbook and the step-5b web research are
#   recorded there and are no longer inputs.
#   ROR_DIR holds ror_orgs.csv and ror_names.csv (from ror_small.zip)
#   OUT_DIR is created; the run writes only there. The scripts and data next to this file are never modified:
#           they are copied to OUT_DIR/work/rules. The LOCAL ID register (local_ids.csv) is the permanent list of
#           every ID ever issued (rulebook 7.5): a re-run finds the same IDs and issues new ones only for new organisations.
set -e
IN=$(cd "$1" && pwd); ROR=$(cd "$2" && pwd); mkdir -p "$3"; OUT=$(cd "$3" && pwd)
SRC=$(cd "$(dirname "$0")" && pwd)
W=$OUT/work; R=$W/rules                       # one folder for scripts + data (was: rules/ and scripts_rules/)
rm -rf "$W"; mkdir -p "$R"
cp -r "$SRC"/. "$R"/
cd "$W"
P="python3 -I"
# ===== RULES (13-15 Oct design): apply to every answer, also new ones =====
$P $R/step1.py "$IN/raw.csv" "$ROR" "$W"
$P $R/step2.py "$W" "$ROR"
$P $R/step3.py "$W" "$ROR"
$P $R/make_unmatched_after3.py "$W"
$P $R/step4.py "$W" "$ROR"
$P $R/step5.py "$W" "$ROR" "$R"
$P $R/make_engine_input.py "$W" $R/settings.json $R/full_input.csv   # spellings the rules engine decides (was a frozen file)
$P $R/export_ledger.py "$R"                         # 14-15 Oct research, deep dive and reviewer decisions, from the ledger
$P $R/step7_rules.py "$W" "$ROR" $R/validation_cleans.csv $R/validation_engine.csv
$P $R/validate.py "$W" "$ROR"
$P $R/step7_rules.py "$W" "$ROR" $R/full_input.csv $R/full_engine.csv
$P $R/step8_assemble.py "$W" "$ROR" "$OUT"
$P $R/step9_review_sheet.py "$W" "$ROR" "$OUT/review_sheet_v2.xlsx"
$P $R/step10_workbook.py "$W" "$OUT"
# ===== 15-17 Oct: typo pass (rule), then the frozen history of the 16-17 Oct passes =====
# Steps 13-29 re-apply the decisions recorded in ledger.csv (batches named after their pass) with the conventions of
# their day. They also hold rules (word order 16, NA check 19, unique names 22, website-confirmed 25, known orgs 27).
# New decisions do NOT go here: they go in ledger batch 'decisions' and are applied by apply_decisions.py below.
$P $R/step11_typo_pass.py "$OUT/institution_mapping.xlsx" "$ROR" $R/settings.json "$OUT"
$P $R/step13_client_check.py "$OUT/mapping_after_typo_pass.csv" "$ROR" "$OUT/mapping_v4.csv"
$P $R/step15_groups.py "$OUT/mapping_v4.csv" "$ROR" $R "$OUT/mapping_v5.csv"
$P $R/step16_word_order.py "$OUT/mapping_v5.csv" "$ROR" "$OUT/mapping_v6a.csv"
$P $R/step18_review.py "$OUT/mapping_v6a.csv" review_16oct "$ROR" "$OUT/mapping_v6b.csv"
$P $R/step19_na_check.py "$OUT/mapping_v6b.csv" "$OUT/mapping_v6c.csv"
$P $R/step20_ministries.py "$OUT/mapping_v6c.csv" "$ROR" $R "$OUT/mapping_v7.csv"
$P $R/step18_review.py "$OUT/mapping_v7.csv" review_unis_16oct "$ROR" "$OUT/mapping_v8a.csv"
$P $R/step21_name_fixes.py "$OUT/mapping_v8a.csv" "$OUT/mapping_v8.csv"
$P $R/step18_review.py "$OUT/mapping_v8.csv" review_16oct_b "$ROR" "$OUT/mapping_v8c.csv"
$P $R/step22_unique_names.py "$OUT/mapping_v8c.csv" "$ROR" $R/settings.json "$OUT/mapping_v10a.csv"
$P $R/step23_client_unis.py "$OUT/mapping_v10a.csv" client_unis_16oct "$ROR" "$OUT/mapping_v10.csv"
$P $R/step24_search.py "$OUT/mapping_v10.csv" search_16oct "$ROR" $R "$OUT/mapping_v10b.csv"
$P $R/step25_verified_unis.py "$OUT/mapping_v10b.csv" $R "$OUT/mapping_v11.csv"
$P $R/step27_known_orgs.py "$OUT/mapping_v11.csv" "$ROR" $R "$OUT/mapping_v12.csv" "$OUT/institution_mapping.xlsx"
$P $R/step28_search_all.py "$OUT/mapping_v12.csv" search_all_16oct "$ROR" $R "$OUT/mapping_v16.csv"
$P $R/step29_review_17oct.py "$OUT/mapping_v16.csv" $R "$OUT/mapping_v19a.csv"
# ===== RULES added 17 Oct (v21) =====
$P $R/step29b_owner_rule.py "$OUT/mapping_v19a.csv" "$ROR" "$OUT/mapping_v19b.csv"   # rule 3a: owner, not organisation
# ===== NEW DECISIONS (from 18 Oct): ledger batch "decisions", one documented applier (rulebook step 7) =====
$P $R/apply_decisions.py "$OUT/mapping_v19b.csv" "$ROR" $R "$OUT/mapping_v19.csv"
# ===== FINAL OUTPUT =====
# report for the client: her unmatched-universities list with today's outcome (v10a = the 'v9' state)
[ -f "$IN/ret.xlsx" ] && $P $R/step26_unmatched_list.py "$IN/ret.xlsx" "$OUT/mapping_v10a.csv" "$OUT/mapping_v11.csv" "$OUT/mapping_v19.csv" "$OUT/unmatched_universities.xlsx"
$P $R/step30_finalise.py "$OUT/mapping_v19.csv" "$ROR" "$OUT/mapping_final.csv"
$P $R/step31_workbook.py "$OUT/mapping_final.csv" $R/ledger.csv $R/local_ids.csv "$OUT/institution_mapping_final.xlsx" "Institution mapping – v23"
echo "run complete"
