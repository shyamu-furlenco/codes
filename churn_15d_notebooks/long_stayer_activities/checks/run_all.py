"""Run every notebook cell's pandas part on the local pulls, print all outputs, save the chart to $TMPDIR/chart.png."""
import os, re
import pandas as pd
from common import DATA, NB, head

G = {}
exec(open(NB + "c02.py").read(), G)
exec(head(NB + "c03.py"), G)
G["refreshed"] = pd.read_pickle(DATA + "refreshed.pkl").iloc[0, 0]
G["cohort"], G["items_now"] = pd.read_pickle(DATA + "cohort.pkl"), pd.read_pickle(DATA + "items.pkl")
G["requests"], G["full_req"] = pd.read_pickle(DATA + "returns.pkl"), pd.read_pickle(DATA + "full_req.pkl")
exec(open(NB + "c03b.py").read(), G)
c04 = open(NB + "c04.py").read()
exec("\n".join(l for l in c04[:c04.index("def per_day")].splitlines() if not l.startswith(("ist_date", "uid_of"))), G)
G["raw"] = {n: pd.read_pickle(DATA + f"{n}.pkl") for n in ["upsell", "buyout", "renewal", "long_renewal", "overdue", "replacement",
                                                           "dispute", "late_fee", "concern", "swap", "relocation"]}
G["mandates"], G["tickets"], G["nps"] = pd.read_pickle(DATA + "mandates.pkl"), pd.read_pickle(DATA + "tickets.pkl"), pd.read_pickle(DATA + "nps.pkl")
for cell in ["c05.py", "c05b.py", "c06.py", "c07.py"]:
    print(f"\n########## {cell}")
    exec(open(NB + cell).read().replace("# ---- pandas from here", "# (local) pandas from here"), G)
print("\n########## c08.py")
c08 = open(NB + "c08.py").read()
G["app"] = pd.read_pickle(DATA + "app.pkl")
exec(c08.split("# ---- spark reads ----")[0], G)
exec(c08.split("# ---- pandas from here ----")[1], G)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.show = lambda: plt.savefig(os.path.join(os.environ.get("TMPDIR", "/tmp"), "chart.png"), dpi=70)
exec(open(NB + "c09.py").read(), G)
pd.to_pickle({x: G[x] for x in ["PART_A", "BY_WIN", "PART_B", "ACT", "ACT_EARLY", "FAM", "FAM_EARLY", "EVS", "GLANCE"]},
             os.path.join(os.environ.get("TMPDIR", "/tmp"), "results.pkl"))
print("\nall cells ran")
