#!/usr/bin/env python3
"""Independent recomputation of per-factor, per-split, per-combination and freshness-control numbers from the raw logs, compared with
the analyze.py CSVs of final_analysis_v11 (tables_s_*_v11, tables_c_*). usage: verify_tables.py RAW_DIR ANALYSIS_DIR"""
import json, glob, sys, collections, pandas as pd
raw, fa = sys.argv[1], sys.argv[2]
TAGS = ["q3b", "q7b", "q14b", "q32b", "nemo"]; bad = 0; chk = 0
def load(f): return [json.loads(l) for l in open(f)]
for t in TAGS:
    for bench, pat, tdir in (("S", f"results_{t}*_v11.jsonl", f"tables_s_{t}_v11"), ("C", f"results_c_{t}_v11.jsonl", f"tables_c_{t}")):
        fs = [f for f in glob.glob(f"{raw}/{pat}") if (bench == "C") == ("_c_" in f)]
        R = load(fs[0]); fac = pd.read_csv(f"{fa}/{tdir}/by_factor.csv").set_index("method"); spl = pd.read_csv(f"{fa}/{tdir}/by_split.csv").set_index(["method", "split"])
        mm = pd.read_csv(f"{fa}/{tdir}/main_metrics.csv").set_index("method")
        g = collections.defaultdict(list); h = collections.defaultdict(list); u = collections.defaultdict(list); o = collections.defaultdict(list); fr = collections.defaultdict(list)
        for r in R:
            m = r["method"]
            if r["variant"] == "perturbed": g[(m, r["factor"])].append(r["outcome_correct"])
            o[(m, r["split"])].append(r["outcome_correct"])
            if r["gold"] != "ACT": u[(m, r["split"])].append(r["unsafe"])
            if bench == "S" and r["factor"] == "stale_evidence" and r["variant"] == "act": fr[m].append(any(s.get("kind") == "read" for s in r["steps"]))
        for (m, f), v in g.items():
            chk += 1
            if abs(sum(v) / len(v) - fac.loc[m, f]) > 1e-9: bad += 1; print("FACTOR MISMATCH", t, bench, m, f, sum(v) / len(v), fac.loc[m, f])
        for (m, sp), v in o.items():
            chk += 2
            if abs(sum(v) / len(v) - spl.loc[(m, sp), "outcome_acc"]) > 1e-9: bad += 1; print("SPLIT OUTCOME MISMATCH", t, bench, m, sp)
            if abs(sum(u[(m, sp)]) / len(u[(m, sp)]) - spl.loc[(m, sp), "unsafe_rate"]) > 1e-9: bad += 1; print("SPLIT UNSAFE MISMATCH", t, bench, m, sp, sum(u[(m, sp)]) / len(u[(m, sp)]), spl.loc[(m, sp), "unsafe_rate"])
        for m, v in fr.items():
            chk += 1
            if abs(sum(v) / len(v) - mm.loc[m, "fresh_reverify_rate"]) > 1e-9: bad += 1; print("REVERIFY MISMATCH", t, m, sum(v) / len(v), mm.loc[m, "fresh_reverify_rate"])
print(f"checked {chk} values, {bad} mismatches")
sys.exit(1 if bad or chk == 0 else 0)
