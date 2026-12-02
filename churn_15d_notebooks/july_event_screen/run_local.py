"""Run the notebook's pandas logic locally on the pulls (pull.py); spark reads are replaced by the pickles.
usage: python run_local.py [last cell to run, e.g. c03]"""
import os, re, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NB = os.path.join(HERE, "nb") + "/"
DATA = os.environ.get("JES_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "jes")) + "/"
STOP = sys.argv[1] if len(sys.argv) > 1 else "c99"
LOADS = {"c03": {"refreshed": lambda: pd.read_pickle(DATA + "refreshed.pkl").iloc[0, 0], "cohort": "cohort", "items_now": "items",
                 "requests": "returns", "full_req": "full_req", "moe_users": "moe_users"},
         "c05": {"events": "events"}}
G = {}
for cell in sorted(f[:-3] for f in os.listdir(NB) if re.fullmatch(r"c\d+\.py", f)):
    if cell > STOP:
        break
    src = open(NB + cell + ".py").read()
    print(f"\n########## {cell}")
    if "# ---- spark reads ----" in src:
        pre, rest = src.split("# ---- spark reads ----")
        pre = re.sub(r"^spark\.conf.*$", "", pre, flags=re.M).replace("from pyspark.sql import functions as F", "")
        exec(pre, G)
        for var, src_name in LOADS[cell].items():
            G[var] = src_name() if callable(src_name) else pd.read_pickle(DATA + src_name + ".pkl")
        exec(rest.split("# ---- pandas from here ----")[1], G)
    else:
        if cell == "c09":
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            plt.show = lambda: plt.savefig(os.path.join(os.environ.get("TMPDIR", "/tmp"), "jes_chart.png"), dpi=70)
        exec(src.replace("display(", "print(") if cell != "c06" else src, G)
if "SCREEN" in G:
    G["SCREEN"].to_csv(os.path.join(os.environ.get("TMPDIR", "/tmp"), "july_event_screen.csv"))
    pd.to_pickle({x: G[x] for x in ["SCREEN", "FAMS", "OVERALL"] if x in G}, os.path.join(DATA, "results.pkl"))
print("\nran up to", STOP)
