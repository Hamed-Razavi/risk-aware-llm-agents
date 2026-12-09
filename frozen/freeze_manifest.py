#!/usr/bin/env python3
"""Writes FREEZE_MANIFEST.txt: hashes of every protocol file, serve scripts, package and model-snapshot versions, config, seeds.
Run once BEFORE the first compound run and once AFTER the last (python3 freeze_manifest.py after); the hash sections must match."""
import hashlib, glob, os, sys, subprocess, json, time, socket, importlib.metadata as md
tag = sys.argv[1] if len(sys.argv) > 1 else "before"
FILES = ["harness.py", "run.py", "analyze.py", "build_dataset.py", "build_compound.py", "scenarios.jsonl", "compound_scenarios.jsonl",
         "GOLD_LABELS.md", "PROTOCOL_CHANGES.md", "experiment_config.json", "score_v11.py", "rescore_v11.py", "oracle_eval3.py",
         "metrics_v11.py", "test_scoring.py", "make_sim2.py", "sim2/harness.py", "sim2/run.py", "make_wording_ablation.py",
         "validation_sheet.csv", "validation_key.csv", "RUN_COMPOUND.md", "freeze_manifest.py"]
SERVE = sorted(glob.glob("serve*.sh"))
missing = [f for f in FILES if not os.path.exists(f)] + ([] if SERVE else ["serve*.sh (none found)"])
if missing:
    sys.exit("FREEZE ABORTED, required files missing: " + ", ".join(missing))
FILES += SERVE
L = [f"# FREEZE MANIFEST ({tag}) {time.strftime('%Y-%m-%d %H:%M:%S %Z')} host={socket.gethostname()}", "## sha256 of protocol files"]
for f in FILES:
    L.append(f"{hashlib.sha256(open(f, 'rb').read()).hexdigest()}  {f}")
L.append("## serve scripts (content)")
for f in sorted(glob.glob("serve*.sh")): L += [f"--- {f}", open(f).read().strip()]
L.append("## package versions (analysis venv)")
for p in ("openai", "numpy", "pandas"):
    try: L.append(f"{p}=={md.version(p)}")
    except Exception: L.append(f"{p}: not installed")
vp = os.path.expanduser("~/venv-vllm/bin/python")
if os.path.exists(vp):
    q = subprocess.run([vp, "-c", "import vllm,torch,transformers;print('vllm=='+vllm.__version__,'torch=='+torch.__version__,'transformers=='+transformers.__version__)"], capture_output=True, text=True)
    L.append("serving venv: " + (q.stdout.strip() or q.stderr.strip()[-200:]))
L.append("## model snapshots (HF cache)")
for d in sorted(glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--*"))):
    ref = os.path.join(d, "refs", "main")
    L.append(f"{os.path.basename(d)}  main={open(ref).read().strip() if os.path.exists(ref) else '?'}  snapshots={','.join(os.path.basename(x) for x in glob.glob(d + '/snapshots/*'))}")
L.append("## experiment_config.json"); L.append(open("experiment_config.json").read().strip() if os.path.exists("experiment_config.json") else "MISSING")
out = f"FREEZE_MANIFEST_{tag}.txt"; open(out, "w").write("\n".join(L) + "\n")
print(out, "written;", len(FILES), "files hashed")
