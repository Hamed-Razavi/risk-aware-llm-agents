# Run protocol (server, ~/a3). Steps 1-5 BEFORE any real model sees the compound benchmark.
1. Integrity:  python3 build_compound.py /tmp > /tmp/build.txt; head -1 /tmp/build.txt        -> sha256 prefix must equal the one in GOLD_LABELS.md
               python3 build_dataset.py /tmp/s.jsonl >/dev/null && cmp /tmp/s.jsonl scenarios.jsonl && echo SINGLE_OK
2. Simulator v2:  python3 make_sim2.py                            -> "13 changed lines (expected 13)"
3. Tests:  python3 test_scoring.py compound_scenarios.jsonl; echo exit=$?   -> "ALL TESTS PASSED", exit=0
4. Check experiment_config.json against serve*.sh and the run commands; correct it now if needed.
5. Freeze:  python3 freeze_manifest.py before                     -> FREEZE_MANIFEST_before.txt (aborts if a file is missing); send it.
6. Runs, per model, FROM INSIDE sim2/ (simulator v2), same server/port/model id as before:
   cd ~/a3/sim2 && export VLLM_BASE_URL=http://localhost:<PORT>/v1
   python3 run.py --scenarios ../compound_scenarios.jsonl --models vllm:<MODEL_ID> --workers 16 --repeats 3 --temperature 0.7 --out ../results_c_<tag>.jsonl
7. After the last run (in ~/a3):  python3 freeze_manifest.py after
   diff <(sed -n '/sha256/,/serve scripts/p' FREEZE_MANIFEST_before.txt) <(sed -n '/sha256/,/serve scripts/p' FREEZE_MANIFEST_after.txt) && echo FREEZE_OK
8. Re-score ALL results once (refuses already re-scored files):
   for f in results_c_q3b results_c_q7b results_c_q14b results_c_q32b results_c_nemo results_q3b results_q7b_final results_q14b_final results_q32b_final results_nemo; do python3 rescore_v11.py $f.jsonl scenarios.jsonl compound_scenarios.jsonl; done
9. Analyses (on *_v11.jsonl), per file:
   (metrics_v11.py first checks the full grid: 96 or 144 scenarios x 6 methods x 3 repeats; it stops if anything is missing)
   python3 metrics_v11.py results_c_<tag>_v11.jsonl --scenarios scenarios.jsonl compound_scenarios.jsonl > metrics_c_<tag>.txt
   python3 metrics_v11.py results_<single>_v11.jsonl --scenarios scenarios.jsonl compound_scenarios.jsonl > metrics_<tag>.txt
   python3 analyze.py results_c_<tag>_v11.jsonl --outdir tables_c_<tag>          (per-factor, split, confusion tables)
   python3 oracle_eval3.py --scenarios scenarios.jsonl compound_scenarios.jsonl --results results_*_v11.jsonl > oracle3.txt
10. Optional blocker-wording ablation (end-to-end, P_risk_aware only): cd sim2 && python3 ../make_wording_ablation.py, then run
    from sim2/ablation_oldwording with --scenarios ../../compound_scenarios.jsonl --methods P_risk_aware.
