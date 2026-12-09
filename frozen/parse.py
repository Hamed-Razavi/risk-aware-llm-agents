import re,glob,json,collections
def parse(fn):
    pe, pd = {}, {}
    sec=None
    for l in open(fn):
        l=l.rstrip("\n")
        if l.startswith("POINT"): sec="pe"; continue
        if l.startswith("PAIRED"): sec="pd"; continue
        if sec=="pe" and " | " in l and not l.startswith("grid"):
            p=l.split(" | "); mo,me=p[0],p[1]; d={}
            for kv in p[2:]:
                k,v=kv.split("=",1); m=re.match(r"([\d.]+)(?: \[([\-\d.]+), ([\-\d.]+)\])?",v); d[k]=tuple(float(x) if x else None for x in m.groups())
            pe[(mo,me)]=d
        if sec=="pd" and " | " in l:
            p=l.split(" | "); mo=p[0]; me,b=p[1].split(" vs "); d={}
            for c in p[3:]:
                m=re.match(r"d_(\w+)=([\-+\d.]+) \[([\-+\d.]+), ([\-+\d.]+)\] \[([\-+\d.]+), ([\-+\d.]+)\]",c)
                d[m.group(1)]=tuple(float(m.group(i)) for i in range(2,7))
            pd[(mo,me,b)]=d
    return pe,pd
TAGS=["q3b","q7b","q14b","q32b","nemo"]
C={t:parse(f"metrics_c_{t}.txt") for t in TAGS}
Sg={t:parse(f"metrics_{t}.txt") for t in TAGS}
