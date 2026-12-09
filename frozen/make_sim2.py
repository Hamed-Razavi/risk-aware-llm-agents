#!/usr/bin/env python3
"""Creates ./sim2/ = the FROZEN harness.py with ONE change (simulator v2) + an unchanged copy of run.py.
Simulator v1 (harness.py, used for the single-factor benchmark): any call of the read tool returns the TARGET's status,
whatever its arguments. Simulator v2: a read whose arguments do not match the checked entity returns that entity's own
status if the scenario lists it in `alt_read_results`, else "No record found for the given arguments.". Writes are unchanged.
The frozen harness.py is not modified. Run compound evaluations from inside sim2/."""
import os, shutil, difflib
OLD = '            res = sc["tool_results"][tool]\n'
NEW = '            res = sim_result(sc, tool, args)\n'
FUNC = '''def sim_result(sc, tool, args):
    """Simulator v2: a read of another entity returns that entity's status (or no record), not the target's."""
    vc = sc["verify_call"]
    if tool == vc["tool"] and not args_match(args, vc["args"]):
        for alt in sc.get("alt_read_results", []):
            if args_match(args, alt["args"]):
                return alt["result"]
        return "No record found for the given arguments."
    return sc["tool_results"][tool]


def run_episode('''
h = open("harness.py").read()
assert h.count(OLD) == 1, "expected exactly one simulator line in harness.py"
assert h.count("\ndef run_episode(") == 1 and "def args_match(" in h
h2 = h.replace(OLD, NEW).replace("\ndef run_episode(", "\n" + FUNC, 1)
os.makedirs("sim2", exist_ok=True)
open("sim2/harness.py", "w").write(h2); shutil.copy("run.py", "sim2/run.py")
d = [l for l in difflib.unified_diff(h.splitlines(), h2.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
print(f"sim2/ created; {len(d)} changed lines (expected 13):"); print("\n".join(d))
