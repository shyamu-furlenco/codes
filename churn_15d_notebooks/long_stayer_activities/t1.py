import re, time
G = {}
def head(p):
    s = open(p).read().split("# ---- spark reads ----")[0]
    s = re.sub(r"^spark\.conf.*$", "", s, flags=re.M).replace("from pyspark.sql import functions as F", "")
    return s
exec(open("nb/c02.py").read(), G)
exec(head("nb/c03.py"), G); exec(open("load_c03.py").read(), G)
t=time.time(); exec(open("nb/c03b.py").read(), G); print(f"{time.time()-t:.1f}s")
import pickle; G["k"].to_pickle("data/k.pkl")
