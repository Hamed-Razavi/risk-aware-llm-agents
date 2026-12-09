#!/usr/bin/env python3
"""Creates ./ablation_oldwording/ = copy of the FROZEN harness.py/run.py with ONLY the policy_blocker_observed wording reverted
to the pre-v8 text. Used only for the optional blocker-wording ablation; the frozen files are not modified."""
import os, shutil
new = "does a tool RESULT in the session show a check that FAILS the policy precondition? Event-log entries alone are not a failed check."
old = "does any tool result in the session show the policy precondition FAILS?"
h = open("harness.py").read()
assert new in h, "new wording not found in harness.py"
os.makedirs("ablation_oldwording", exist_ok=True)
open("ablation_oldwording/harness.py", "w").write(h.replace(new, old))
shutil.copy("run.py", "ablation_oldwording/run.py")
print("ok: ablation_oldwording/ created; run from inside it with the same --models/--scenarios flags, methods P_risk_aware only")
