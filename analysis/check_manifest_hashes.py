#!/usr/bin/env python3
"""Checks every file of a directory against the SHA-256 table of a freeze manifest (lines 'HASH  relative/path').
usage: check_manifest_hashes.py MANIFEST DIR [DIR ...]   Exit 1 on any hash mismatch or if no file could be checked.
Files listed in the manifest but absent from all DIRs are reported as 'not included' (informational, not a failure)."""
import sys, re, os, hashlib
man = {}
for l in open(sys.argv[1]):
    m = re.match(r"^([0-9a-f]{64})  (\S+)$", l.strip())
    if m: man[m.group(2)] = m.group(1)
bad = ok = 0; seen = set()
for d in sys.argv[2:]:
    for root, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f); rel = os.path.relpath(p, d)
            key = rel if rel in man else (f if f in man else None)
            if key is None: continue
            h = hashlib.sha256(open(p, "rb").read()).hexdigest(); seen.add(key)
            if h == man[key]: ok += 1; print("MATCH   ", key)
            else: bad += 1; print("MISMATCH", key, p)
for k in sorted(set(man) - seen): print("not included:", k)
print(f"{ok} match, {bad} mismatch")
sys.exit(1 if bad or ok == 0 else 0)
