"""How sure was nimble on each table the live wide gate passed? (scratch, no model)
For each passing table: QD yes-probability in both orders, the row picked in each order with its probability, whether
the two orders picked the same row, and which pass rules keep it.
usage: python3 gate_conf.py <inventory dir> <GATE53.json>
"""
import glob, json, os, sys

inv_dir, g53 = sys.argv[1], sys.argv[2]
gates = {}
for f in sorted(glob.glob(os.path.join(inv_dir, "*.json"))):
    g = json.load(open(f)).get("wide_gate")
    if g:
        gates[os.path.basename(f)[:-5]] = g
if os.path.exists(g53):
    for p, g in json.load(open(g53)).items():
        gates.setdefault(p, g)


def qd_yes(d):
    return [round(x[1].get("yes", 0), 2) for x in d.get("qd") or []]


def rows(d):
    return [(x[0], round(x[1].get(x[0], 0), 2), round(x[1].get("none", 0), 2)) for x in d.get("qrv") or []]


rules = {"now": 0, "QD yes>=.6 either, or same row both >=.6": 0, "same row both orders": 0}
print(f"{'table':26s} {'QD yes (o1,o2)':16s} {'row o1':16s} {'row o2':16s} same  rules kept")
for p, g in sorted(gates.items()):
    for j, d in sorted(g.items(), key=lambda x: int(x[0])):
        if not d.get("pass"):
            continue
        qy, rr = qd_yes(d), rows(d)
        picks = [r for r in rr if r[0] != "none"]
        same = len(picks) == 2 and picks[0][0] == picks[1][0]
        qd_ok = any(y >= 0.6 for y in qy)
        row_ok = same and all(r[1] >= 0.6 for r in picks)
        keep = []
        rules["now"] += 1
        if same:
            rules["same row both orders"] += 1; keep.append("same")
        if qd_ok or row_ok:
            rules["QD yes>=.6 either, or same row both >=.6"] += 1; keep.append("conf")
        fmt = lambda r: f"{r[0]} {r[1]:.2f}/n{r[2]:.2f}"
        print(f"{p + ' t' + j:26s} {str(qy):16s} {fmt(rr[0]) if rr else '-':16s} {fmt(rr[1]) if len(rr) > 1 else '-':16s} "
              f"{'yes ' if same else 'no  '}  {','.join(keep) or '-'}")
print(rules)
