#!/usr/bin/env bash
# Recomputes the reported numbers from the raw episode logs. No model is run. Requires python3 with numpy and pandas.
# Exit status is nonzero if any verification fails.
cd "$(dirname "$0")"; FAIL=0; mkdir -p recheck
fail() { echo "FAILED: $1"; FAIL=1; }
for t in q3b q7b q14b nemo; do f=$(ls raw_logs/results_${t}*_v11.jsonl | grep -v _c_); python3 frozen/metrics_v11.py $f --scenarios frozen/scenarios.jsonl frozen/compound_scenarios.jsonl > recheck/metrics_$t.txt || fail "metrics $t"; done
python3 frozen/metrics_v11.py raw_logs/results_q32b_final_v11.jsonl --scenarios frozen/scenarios.jsonl frozen/compound_scenarios.jsonl > recheck/metrics_q32b.txt || fail "metrics q32b"
for t in q3b q7b q14b q32b nemo; do python3 frozen/metrics_v11.py raw_logs/results_c_${t}_v11.jsonl --scenarios frozen/scenarios.jsonl frozen/compound_scenarios.jsonl > recheck/metrics_c_$t.txt || fail "metrics c_$t"; done
python3 frozen/oracle_eval3.py --scenarios frozen/scenarios.jsonl frozen/compound_scenarios.jsonl --results raw_logs/results_*_v11.jsonl > recheck/oracle3.txt || fail "oracle"
for f in recheck/*.txt; do if diff -q $f final_analysis_v11/$(basename $f) >/dev/null; then echo "identical $(basename $f)"; else fail "$(basename $f) differs from final_analysis_v11"; fi; done
python3 analysis/verify_tables.py raw_logs final_analysis_v11 || fail "verify_tables.py"
rm -rf rawtmp analysis/out_check; mkdir -p rawtmp
cp frozen/scenarios.jsonl frozen/compound_scenarios.jsonl raw_logs/*.jsonl rawtmp/
python3 analysis/item_level.py rawtmp analysis/out_check || fail "item_level.py"
python3 analysis/stale32b_failures.py rawtmp analysis/out_check || fail "stale32b_failures.py"
diff -q analysis/out_check/item_level_pr.csv analysis/out/item_level_pr.csv >/dev/null || fail "item_level_pr.csv differs from the shipped copy"
diff -q analysis/out_check/stale32b_failures.csv analysis/out/stale32b_failures.csv >/dev/null || fail "stale32b_failures.csv differs from the shipped copy"
python3 analysis/check_manifest_hashes.py manifests/FREEZE_MANIFEST_before.txt frozen server_files || fail "manifest hashes"
rm -rf rawtmp analysis/out_check recheck
if [ $FAIL -eq 0 ]; then echo "ALL CHECKS PASSED"; else echo "SOME CHECKS FAILED"; fi
exit $FAIL
