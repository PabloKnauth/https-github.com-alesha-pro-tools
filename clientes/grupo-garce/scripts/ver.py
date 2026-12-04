import json,sys
W=json.load(open(sys.argv[1])); gap=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
line=[];t0=None;prev=None
def out():
    if line: print(f"{t0:6.2f}-{prev:6.2f} "+" ".join(line))
for w in W:
    s,e,t=w[0],w[1],w[2]; p=w[3] if len(w)>3 else 1
    if prev is not None and s-prev>gap: out(); line=[]; t0=None
    if t0 is None: t0=s
    line.append(t+("?" if p<0.5 else "")); prev=e
out()
