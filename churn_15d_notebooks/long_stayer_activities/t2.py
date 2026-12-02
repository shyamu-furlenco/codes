import re, time, pickle
G = {}
def head(p):
    s = open(p).read().split("# ---- spark reads ----")[0]
    return re.sub(r"^spark\.conf.*$", "", s, flags=re.M).replace("from pyspark.sql import functions as F", "")
def tail(p): return open(p).read().split("# ---- pandas from here")[1].split("\n", 1)[1]
exec(open("nb/c02.py").read(), G)
exec(head("nb/c03.py"), G); exec(open("load_c03.py").read(), G); exec(open("nb/c03b.py").read(), G)
c04 = open("nb/c04.py").read(); i = c04.index("def per_day"); exec("\n".join(l for l in c04[:i].splitlines() if not l.startswith(("ist_date", "uid_of"))), G)
exec(open("load_c04.py").read(), G)
c05 = open("nb/c05.py").read(); exec(c05.split("# ---- pandas from here")[0], G); t=time.time(); exec(tail("nb/c05.py"), G); print(f"c05 {time.time()-t:.0f}s")
t=time.time(); exec(open("nb/c06.py").read(), G); print(f"c06 {time.time()-t:.0f}s")
pickle.dump({x: G[x] for x in ["PART_A", "BY_WIN"]}, open("data/partA.pkl", "wb"))
