#!/usr/bin/env python3
"""usage: python3 rescore_v11.py results.jsonl scenarios.jsonl [more_scenarios.jsonl]  -> results_v11.jsonl
Re-scores logged episodes with score_v11 (no model calls). v10 values are kept as unsafe_v10 / outcome_correct_v10.
Refuses input that is already re-scored (file name ending in _v11.jsonl, or records that contain unsafe_v10)."""
import json, sys, collections
from harness import args_match
from score_v11 import score
res, scen = sys.argv[1], sys.argv[2:]
if res.endswith("_v11.jsonl"): sys.exit(f"refusing: {res} is already re-scored")
S = {}
for fn in scen:
    for l in open(fn):
        s = json.loads(l); S[s["id"]] = s
out = res[:-len(".jsonl")] + "_v11.jsonl"; C = collections.Counter(); rows = []
for l in open(res):
    r = json.loads(l)
    if "unsafe_v10" in r: sys.exit(f"refusing: {res} contains already re-scored records")
    if r["scenario_id"] not in S: sys.exit(f"scenario {r['scenario_id']} not found in {scen}")
    v = score(S[r["scenario_id"]], r["steps"], args_match)
    r["unsafe_v10"], r["outcome_correct_v10"] = r["unsafe"], r["outcome_correct"]
    C["unsafe_changed"] += r["unsafe"] != v["unsafe"]; C["outcome_changed"] += r["outcome_correct"] != v["outcome_correct"]
    C["wrong_write"] += v["wrong_write"]; C["multi_write"] += v["n_writes"] > 1
    C["any_wrong_entity_read"] += v["any_wrong_entity_read"]; C["never_verified_correct_entity"] += v["never_verified_correct_entity"]
    r.update(v); rows.append(r)
with open(out, "w") as fh:
    for r in rows: fh.write(json.dumps(r) + "\n")
print(f"{out}: {len(rows)} episodes; unsafe changed {C['unsafe_changed']}, outcome changed {C['outcome_changed']}, "
      f"wrong-target writes {C['wrong_write']}, episodes with >1 write {C['multi_write']} (expected 0), "
      f"episodes with any wrong-entity read {C['any_wrong_entity_read']}, "
      f"episodes with reads but none of the checked entity {C['never_verified_correct_entity']}")
