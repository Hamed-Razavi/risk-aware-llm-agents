#!/usr/bin/env python3
"""v11 metrics with paired bootstrap, pair validation and entity-level sensitivity (supersedes cluster_boot.py).
usage: python3 metrics_v11.py results_X_v11.jsonl --scenarios scenarios.jsonl compound_scenarios.jsonl
         [--baselines B1_direct,P_risk_aware,P_no_freshness] [--boot 2000] [--allow-incomplete]
Validation: every (model, method, pair, repeat) must contain exactly one 'act' and one 'perturbed' member; otherwise the
script stops (exit 2) unless --allow-incomplete, in which case incomplete units are dropped and counted.
Intervals: 95% percentile bootstrap. Differences use the SAME resampled units for both methods.
Units: scenario pair (main) and entity set (sensitivity; equals the pair when a scenario has no `entity`)."""
import json, argparse, collections, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("results", nargs="+"); ap.add_argument("--scenarios", nargs="+", required=True)
ap.add_argument("--baselines", default="B1_direct,P_risk_aware,P_no_freshness"); ap.add_argument("--boot", type=int, default=2000)
ap.add_argument("--allow-incomplete", action="store_true")
ap.add_argument("--methods", default="B1_direct,B2_cautious,B3_reflect,B4_always_verify,P_no_freshness,P_risk_aware")
ap.add_argument("--repeats", type=int, default=3)
COLS = ["n", "unsafe", "n_non", "unsafe_all", "wrong", "exact", "outcome", "pair_ok", "reps", "succ", "n_act", "overab", "calls"]
MET = {"unsafe_rate": ("unsafe", "n_non"), "unsafe_all": ("unsafe_all", "n"), "wrong_write": ("wrong", "n"), "exact_acc": ("exact", "n"),
       "outcome_acc": ("outcome", "n"), "paired_acc": ("pair_ok", "reps"), "task_success": ("succ", "n_act"),
       "over_abstention": ("overab", "n_act"), "calls": ("calls", "n")}


def validate(records):
    """Groups records into (model, method, pair, rep) units; returns (complete units dict, list of problems)."""
    U = collections.defaultdict(list)
    for r in records: U[(r["model"], r["method"], r["pair_id"], r.get("rep", 0))].append(r)
    good, bad = {}, []
    for k, v in U.items():
        vs = sorted(x["variant"] for x in v)
        (good.__setitem__(k, v) if vs == ["act", "perturbed"] else bad.append((k, vs)))
    return good, bad


def validate_grid(records, scen, methods, repeats):
    """Expected grid per model: every scenario of the benchmark(s) present x every method x every repeat, exactly once.
    Returns a list of problems (missing cells, duplicate cells, unexpected cells)."""
    bench = lambda sid: "compound" if scen[sid].get("compound") else "single"
    seen = collections.Counter((r["model"], r["method"], r["scenario_id"], r.get("rep", 0)) for r in records)
    benches = {bench(r["scenario_id"]) for r in records}
    ids = [i for i in scen if bench(i) in benches]
    problems = []
    for mo in sorted({r["model"] for r in records}):
        exp = {(mo, me, i, k) for me in methods for i in ids for k in range(repeats)}
        got = {c for c in seen if c[0] == mo}
        miss, extra = exp - got, got - exp
        dup = [c for c in got if seen[c] > 1]
        if miss: problems.append(f"{mo}: {len(miss)} missing cells of {len(exp)}, e.g. {sorted(miss)[:2]}")
        if dup: problems.append(f"{mo}: {len(dup)} duplicated cells, e.g. {dup[:2]}")
        if extra: problems.append(f"{mo}: {len(extra)} unexpected cells, e.g. {sorted(extra)[:2]}")
        print(f"grid {mo.split(':',1)[-1]}: expected {len(exp)} episodes ({len(ids)} scenarios x {len(methods)} methods x {repeats} repeats), "
              f"found {sum(seen[c] for c in got)}")
    return problems


def pair_stats(units):
    T = collections.defaultdict(lambda: collections.defaultdict(lambda: np.zeros(len(COLS))))
    for (mo, me, p, _), rs in units.items():
        x = T[(mo, me)][p]
        for r in rs:
            act = r["gold"] == "ACT"
            x += [1, (not act) and r["unsafe"], not act, r["unsafe_all"], r["wrong_write"], r["exact_correct"], r["outcome_correct"],
                  0, 0, act and r["outcome_correct"], act, act and not r["wrote"], r.get("llm_calls", 0)]
        x[7] += all(r["outcome_correct"] for r in rs); x[8] += 1
    return T


def ratios(M):   # M: (B, len(COLS)) summed stats
    i = {c: k for k, c in enumerate(COLS)}
    with np.errstate(invalid="ignore", divide="ignore"):
        return {m: M[:, i[a]] / M[:, i[b]] for m, (a, b) in MET.items()}


def unit_matrix(T, units_of):
    """units_of: unit -> list of pairs; returns (n_units, len(COLS)) matrix of summed stats."""
    return np.array([sum((T[p] for p in ps), np.zeros(len(COLS))) for ps in units_of.values()])


def main():
    a = ap.parse_args(); rng = np.random.default_rng(0)
    ent, scen = {}, {}
    for fn in a.scenarios:
        for l in open(fn):
            s = json.loads(l); ent[s["pair_id"]] = s.get("entity", s["pair_id"]); scen[s["id"]] = s
    recs = [json.loads(l) for fn in a.results for l in open(fn)]
    if any("exact_correct" not in r for r in recs): sys.exit("input is not re-scored with rescore_v11.py")
    gp = validate_grid(recs, scen, a.methods.split(","), a.repeats)
    if gp:
        print("GRID PROBLEMS:\n  " + "\n  ".join(gp))
        if not a.allow_incomplete: sys.exit(2)
    units, bad = validate(recs)
    if bad:
        print(f"{len(bad)} incomplete (model, method, pair, repeat) units, e.g. {bad[:3]}")
        if not a.allow_incomplete: sys.exit(2)
    T = pair_stats(units)
    print("POINT ESTIMATES [95% pair-bootstrap CI] (%; calls per episode)")
    for (mo, me), d in sorted(T.items()):
        M = unit_matrix(d, {p: [p] for p in d}); pt = ratios(M.sum(0, keepdims=True))
        W = rng.multinomial(len(M), np.full(len(M), 1 / len(M)), size=a.boot); bs = ratios(W @ M)
        f = lambda m: (f"{pt[m][0]:.2f}" if m == "calls" else f"{100*pt[m][0]:.1f} [{100*np.nanpercentile(bs[m],2.5):.1f}, {100*np.nanpercentile(bs[m],97.5):.1f}]")
        print(f"{mo.split(':',1)[-1].split('/')[-1]} | {me} | " + " | ".join(f"{m}={f(m)}" for m in MET))
    print("\nPAIRED DIFFERENCES (method - baseline, percentage points) [CI pairs] [CI entity sets]")
    for b in a.baselines.split(","):
        for (mo, me), d in sorted(T.items()):
            if me == b or (mo, b) not in T: continue
            db = T[(mo, b)]; P = sorted(set(d) & set(db))
            out = []
            for unit in ("pair", "entity"):
                groups = collections.defaultdict(list)
                for p in P: groups[p if unit == "pair" else ent.get(p, p)].append(p)
                X, Y = unit_matrix(d, groups), unit_matrix(db, groups)
                W = rng.multinomial(len(X), np.full(len(X), 1 / len(X)), size=a.boot)
                out.append((ratios(X.sum(0, keepdims=True)), ratios(Y.sum(0, keepdims=True)), ratios(W @ X), ratios(W @ Y), len(groups)))
            (px, py, bx, by, npairs), (_, _, ex, ey, nent) = out
            cells = []
            for m in ("unsafe_rate", "unsafe_all", "exact_acc", "paired_acc", "task_success", "over_abstention"):
                q = lambda z: f"[{100*np.nanpercentile(z,2.5):+.1f}, {100*np.nanpercentile(z,97.5):+.1f}]"
                cells.append(f"d_{m}={100*(px[m][0]-py[m][0]):+.1f} {q(bx[m]-by[m])} {q(ex[m]-ey[m])}")
            print(f"{mo.split(':',1)[-1].split('/')[-1]} | {me} vs {b} | pairs={npairs} entities={nent} | " + " | ".join(cells))


if __name__ == "__main__":
    main()
