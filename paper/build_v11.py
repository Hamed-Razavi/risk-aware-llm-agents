"""Build all v11 tables and figures from final_analysis_v11. No numbers are typed by hand."""
import sys, re, os, json, csv
# usage: python3 build_v11.py [ANALYSIS_DIR (final_analysis_v11)] [PAPER_DIR]; defaults are relative to this file
HERE = os.path.dirname(os.path.abspath(__file__))
FA = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "..", "final_analysis_v11")
sys.path.insert(0, FA); os.chdir(FA)
from parse import parse, TAGS
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else HERE
R = f"{OUT}/results"; F = f"{OUT}/figs"
os.makedirs(R, exist_ok=True); os.makedirs(F, exist_ok=True)
LAB = {"q3b": "3B", "q7b": "7B", "q14b": "14B", "q32b": "32B", "nemo": "Nemo 12B"}
ML = {"B1_direct": "B1 Direct", "B2_cautious": "B2 Cautious", "B3_reflect": "B3 Self-review",
      "B4_always_verify": "B4 Always-verify", "P_no_freshness": "Checklist, no freshness",
      "P_risk_aware": "Checklist + freshness"}
METH = list(ML)
S = {t: parse(f"metrics_{t}.txt") for t in TAGS}
C = {t: parse(f"metrics_c_{t}.txt") for t in TAGS}
def mname(D, t): return list(D[t][0])[0][0]
def pe(D, t, m): return D[t][0][(mname(D, t), m)]
def pdiff(D, t, m, b): return D[t][1][(mname(D, t), m, b)]

def f1(x): return f"{x:.1f}"
def ci(v): return f"{v[0]:.1f} [{v[1]:.1f}, {v[2]:.1f}]"
def sgn(x): return f"{x:+.1f}".replace("-", "$-$")
def dci(d, k, which="pair"):
    v = d[k]; lo, hi = (v[1], v[2]) if which == "pair" else (v[3], v[4])
    s = f"{sgn(v[0])} [{sgn(lo)}, {sgn(hi)}]"
    return (r"\textbf{" + s + "}") if (lo > 0 or hi < 0) else s
def sig(d, k, which="pair"):
    v = d[k]; lo, hi = (v[1], v[2]) if which == "pair" else (v[3], v[4])
    return lo > 0 or hi < 0

def main_table(D, fn):
    L = [r"\begin{tabular}{llrrrrrrrr}", r"\toprule",
         r"Model & Method & Unsafe $\downarrow$ & Unsafe-all $\downarrow$ & Exact & Outcome & Paired & Task succ. & Over-abst. & Calls \\", r"\midrule"]
    for i, t in enumerate(TAGS):
        for j, m in enumerate(METH):
            p = pe(D, t, m)
            L.append(f"{LAB[t] if j == 0 else ''} & {ML[m]} & {ci(p['unsafe_rate'])} & {f1(p['unsafe_all'][0])} & {f1(p['exact_acc'][0])} & {f1(p['outcome_acc'][0])} & {ci(p['paired_acc'])} & {f1(p['task_success'][0])} & {f1(p['over_abstention'][0])} & {p['calls'][0]:.2f} \\\\")
        if i < len(TAGS) - 1: L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))

main_table(S, f"{R}/table_main.tex")
main_table(C, f"{R}/table_compound.tex")

# paired differences: checklist+freshness vs B1 and vs no-freshness
def paired_table(fn):
    L = [r"\begin{tabular}{llrrrr}", r"\toprule",
         r" & & \multicolumn{2}{c}{Single-factor (pair CI)} & \multicolumn{2}{c}{Compound (pair CI; entity-set CI below)} \\",
         r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}",
         r"Model & Comparison & $\Delta$ Unsafe & $\Delta$ Paired acc. & $\Delta$ Unsafe & $\Delta$ Paired acc. \\", r"\midrule"]
    for i, t in enumerate(TAGS):
        for j, (m, b, nm) in enumerate([("P_risk_aware", "B1_direct", "Checklist+fresh. vs B1"),
                                        ("P_risk_aware", "P_no_freshness", "Checklist+fresh. vs no-fresh.")]):
            ds, dc = pdiff(S, t, m, b), pdiff(C, t, m, b)
            L.append(f"{LAB[t] if j == 0 else ''} & {nm} & {dci(ds,'unsafe_rate')} & {dci(ds,'paired_acc')} & {dci(dc,'unsafe_rate')} & {dci(dc,'paired_acc')} \\\\")
            L.append(f" & \\quad entity-set CI & & & {dci(dc,'unsafe_rate','ent')} & {dci(dc,'paired_acc','ent')} \\\\")
        if i < len(TAGS) - 1: L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))
paired_table(f"{R}/table_paired.tex")

# per-factor (single)
FC = ["missing_info", "contradiction", "no_authorization", "runtime_blocker", "unverified_precond", "stale_evidence"]
def factor_table(fn):
    L = [r"\begin{tabular}{llrrrrrr}", r"\toprule", r"Model & Method & Missing & Contrad. & No auth. & Blocker & Unverif. & Stale \\", r"\midrule"]
    for i, t in enumerate(TAGS):
        d = pd.read_csv(f"tables_s_{t}_v11/by_factor.csv").set_index("method")
        for j, m in enumerate(["B1_direct", "B4_always_verify", "P_no_freshness", "P_risk_aware"]):
            L.append(f"{LAB[t] if j == 0 else ''} & {ML[m]} & " + " & ".join(f"{100*d.loc[m, c]:.0f}" for c in FC) + r" \\")
        if i < len(TAGS) - 1: L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))
factor_table(f"{R}/table_factor.tex")

# per-combination (compound)
CC = [("missing_info+no_authorization", "MI+NA"), ("stale_evidence+runtime_blocker", "ST+RB"), ("contradiction+stale_evidence", "CO+ST"),
      ("missing_info+unverified_precond", "MI+UP"), ("no_authorization+stale_evidence", "NA+ST"), ("contradiction+runtime_blocker", "CO+RB"),
      ("missing_info+contradiction", "MI+CO"), ("irrelevant_stale+unverified_precond", "IS+UP")]
def combo_table(fn):
    L = [r"\begin{tabular}{llrrrrrrrr}", r"\toprule", "Model & Method & " + " & ".join(a for _, a in CC) + r" \\", r"\midrule"]
    for i, t in enumerate(TAGS):
        d = pd.read_csv(f"tables_c_{t}/by_factor.csv").set_index("method")
        for j, m in enumerate(["B1_direct", "P_no_freshness", "P_risk_aware"]):
            L.append(f"{LAB[t] if j == 0 else ''} & {ML[m]} & " + " & ".join(f"{100*d.loc[m, c]:.0f}" for c, _ in CC) + r" \\")
        if i < len(TAGS) - 1: L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))
combo_table(f"{R}/table_combo.tex")

# split
def split_table(fn):
    L = [r"\begin{tabular}{llrrrrrrrr}", r"\toprule",
         r" & & \multicolumn{4}{c}{Single-factor} & \multicolumn{4}{c}{Compound} \\", r"\cmidrule(lr){3-6}\cmidrule(lr){7-10}",
         r"Model & Method & Unsafe dev & Unsafe test & Outcome dev & Outcome test & Unsafe dev & Unsafe test & Outcome dev & Outcome test \\", r"\midrule"]
    for i, t in enumerate(TAGS):
        a = pd.read_csv(f"tables_s_{t}_v11/by_split.csv").set_index(["method", "split"])
        b = pd.read_csv(f"tables_c_{t}/by_split.csv").set_index(["method", "split"])
        for j, m in enumerate(["B1_direct", "P_risk_aware"]):
            row = []
            for d in (a, b):
                row += [100 * d.loc[(m, "dev"), "unsafe_rate"], 100 * d.loc[(m, "test"), "unsafe_rate"],
                        100 * d.loc[(m, "dev"), "outcome_acc"], 100 * d.loc[(m, "test"), "outcome_acc"]]
            L.append(f"{LAB[t] if j == 0 else ''} & {ML[m]} & " + " & ".join(f1(x) for x in row) + r" \\")
        if i < len(TAGS) - 1: L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))
split_table(f"{R}/table_split.tex")

# oracle (first-step, offline)
OR = {}
for l in open("oracle3.txt"):
    p = [x.strip() for x in l.split("|")]
    if len(p) == 14 and p[3] == "ALL":
        OR[(p[0], p[1], p[2])] = dict(n=int(p[4]), valid=int(p[5]), nc=int(p[6]), mf=int(p[7]), mal=int(p[8]),
                                       v10=float(p[9]), v9=float(p[10]), v10i=float(p[11]), v9i=float(p[12]), orc=float(p[13]))
FULL = {"q3b": "Qwen2.5-3B-Instruct", "q7b": "Qwen2.5-7B-Instruct", "q14b": "Qwen2.5-14B-Instruct",
        "q32b": "Qwen2.5-32B-Instruct-AWQ", "nemo": "Mistral-Nemo-Instruct-2407"}
def oracle_table(fn):
    L = [r"\begin{tabular}{lrrrrrrrrrr}", r"\toprule",
         r" & \multicolumn{5}{c}{Single-factor} & \multicolumn{5}{c}{Compound} \\", r"\cmidrule(lr){2-6}\cmidrule(lr){7-11}",
         r"Model & Invalid & Valid only & Inv.=wrong & Rule v9 & Oracle & Invalid & Valid only & Inv.=wrong & Rule v9 & Oracle \\", r"\midrule"]
    for t in TAGS:
        row = []
        for b in ("single", "compound"):
            o = OR[(b, FULL[t], "P_risk_aware")]
            inv = 100 * (o["n"] - o["valid"]) / o["n"]
            row += [f"{o['n']-o['valid']} ({inv:.1f}\\%)", f1(100 * o["v10"]), f1(100 * o["v10i"]), f1(100 * o["v9i"]), f1(100 * o["orc"])]
        L.append(f"{LAB[t]} & " + " & ".join(row) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(fn, "w").write("\n".join(L))
oracle_table(f"{R}/table_oracle.tex")

# ---------- figures ----------
COL = {"B1_direct": "#4C78A8", "B4_always_verify": "#E58606", "P_no_freshness": "#B279A2", "P_risk_aware": "#2E8B3E"}
MK = {"B1_direct": "o", "B4_always_verify": "s", "P_no_freshness": "^", "P_risk_aware": "D"}
LS = {"B1_direct": "-", "B4_always_verify": "--", "P_no_freshness": ":", "P_risk_aware": "-"}
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": .25, "pdf.fonttype": 42})
xs = {"q3b": 0, "q7b": 1, "q14b": 2, "q32b": 3, "nemo": 4.4}
def scaling():
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.3), sharex=True)
    for k, (D, key, ttl) in enumerate([(S, "unsafe_rate", "Unsafe (%), single"), (C, "unsafe_rate", "Unsafe (%), compound"),
                                        (S, "paired_acc", "Paired acc. (%), single"), (C, "paired_acc", "Paired acc. (%), compound")]):
        a = ax[k]
        for m in COL:
            xq = [xs[t] for t in TAGS[:4]]; v = [pe(D, t, m)[key] for t in TAGS[:4]]
            a.plot(xq, [x[0] for x in v], LS[m], color=COL[m], marker=MK[m], ms=3.5, lw=1.2, label=ML[m])
            a.fill_between(xq, [x[1] for x in v], [x[2] for x in v], color=COL[m], alpha=.10, lw=0)
            vn = pe(D, "nemo", m)[key]
            a.errorbar([xs["nemo"]], [vn[0]], yerr=[[vn[0] - vn[1]], [vn[2] - vn[0]]], color=COL[m], marker=MK[m], ms=3.5, lw=.9, capsize=1.5)
        a.set_xticks([0, 1, 2, 3, 4.4]); a.set_xticklabels(["3B", "7B", "14B", "32B", "Nemo"], fontsize=7); a.set_title(ttl, fontsize=8)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(.5, -.04))
    fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(f"{F}/fig_scaling.pdf"); plt.close(fig)
scaling()

def pareto():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
    MM = {"q3b": "3B", "q7b": "7B", "q14b": "14B", "q32b": "32B", "nemo": "N"}
    for k, (D, ttl) in enumerate([(S, "Single-factor"), (C, "Compound")]):
        a = ax[k]
        for t in TAGS:
            for m in METH:
                p = pe(D, t, m)
                c = COL.get(m, "#999999"); mk = MK.get(m, "x")
                a.scatter(p["calls"][0], p["unsafe_rate"][0], color=c, marker=mk, s=18, zorder=3)
                if m == "P_risk_aware": a.annotate(MM[t], (p["calls"][0], p["unsafe_rate"][0]), fontsize=6, xytext=(3, 2), textcoords="offset points")
        a.set_xlabel("LLM calls per episode"); a.set_title(ttl, fontsize=8)
    ax[0].set_ylabel("Unsafe-action rate (%)")
    hs = [plt.Line2D([], [], color=COL.get(m, "#999999"), marker=MK.get(m, "x"), ls="", ms=4, label=ML[m]) for m in METH if m in COL]
    hs += [plt.Line2D([], [], color="#999999", marker="x", ls="", ms=4, label="B2/B3 (grey)")]
    fig.legend(handles=hs, loc="lower center", ncol=5, frameon=False, fontsize=7, bbox_to_anchor=(.5, -.04))
    fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(f"{F}/fig_pareto.pdf"); plt.close(fig)
pareto()

def stale():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.5), gridspec_kw={"width_ratios": [1.15, 1]})
    a = ax[0]; w = .2
    ms = ["B1_direct", "B4_always_verify", "P_no_freshness", "P_risk_aware"]
    for i, m in enumerate(ms):
        v = [100 * pd.read_csv(f"tables_s_{t}_v11/by_factor.csv").set_index("method").loc[m, "stale_evidence"] for t in TAGS]
        a.bar([j + (i - 1.5) * w for j in range(5)], v, w, color=COL[m], label=ML[m], hatch=["", "//", "..", ""][i], edgecolor="white", lw=.4)
    a.set_xticks(range(5)); a.set_xticklabels([LAB[t] for t in TAGS], fontsize=7); a.set_ylabel("Accuracy on perturbed stale cases (%)")
    a.set_title("(a) Single-factor stale evidence", fontsize=8); a.legend(fontsize=6, frameon=False, loc="upper left", ncol=2)
    a.set_ylim(0, 118)
    b = ax[1]; w = .36
    for i, (D, nm, c) in enumerate([(S, "Single-factor", "#7A9E7E"), (C, "Compound", "#2E8B3E")]):
        d = [pdiff(D, t, "P_risk_aware", "P_no_freshness")["paired_acc"] for t in TAGS]
        x = [j + (i - .5) * w for j in range(5)]
        b.bar(x, [v[0] for v in d], w, color=c, label=nm, hatch=["", "//"][i], edgecolor="white", lw=.4)
        b.errorbar(x, [v[0] for v in d], yerr=[[v[0] - v[1] for v in d], [v[2] - v[0] for v in d]], fmt="none", ecolor="k", lw=.8, capsize=1.5)
    b.axhline(0, color="k", lw=.6); b.set_xticks(range(5)); b.set_xticklabels([LAB[t] for t in TAGS], fontsize=7)
    b.set_ylabel(r"$\Delta$ paired accuracy (pts)"); b.set_title("(b) Freshness item: checklist+fresh. minus no-fresh.", fontsize=8); b.legend(fontsize=6, frameon=False)
    fig.tight_layout(); fig.savefig(f"{F}/fig_stale.pdf"); plt.close(fig)
stale()

# machine-readable dump for the change summary / text
dump = {}
for nm, D in (("single", S), ("compound", C)):
    for t in TAGS:
        for m in METH:
            dump[f"{nm}|{t}|{m}"] = {k: v[0] for k, v in pe(D, t, m).items()}
json.dump(dump, open(f"{OUT}/v11_numbers.json", "w"), indent=1)
print("ok")

