"""Shared loader for the robustness checks: runs the notebook's pandas logic on the local pulls (read only)."""
import contextlib, io, os, re
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NB = os.path.join(HERE, "..", "nb") + "/"
DATA = os.environ.get("LS_DATA", "/Users/furlenco/.claude/jobs/748563dc/tmp/ls/data") + "/"
pd.set_option("display.width", 220)


def head(p):
    s = open(p).read().split("# ---- spark reads ----")[0]
    return re.sub(r"^spark\.conf.*$", "", s, flags=re.M).replace("from pyspark.sql import functions as F", "")


def load():
    """Globals after the groups and activity-table cells (k, EV, M, acq, raw, ACTIVITIES, ...)."""
    G = {}
    with contextlib.redirect_stdout(io.StringIO()):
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
        G["mandates"], G["tickets"], G["nps"] = (pd.read_pickle(DATA + "mandates.pkl"), pd.read_pickle(DATA + "tickets.pkl"),
                                                 pd.read_pickle(DATA + "nps.pkl"))
        c05 = open(NB + "c05.py").read()
        exec(c05.split("# ---- pandas from here")[0], G)
        exec(c05.split("# ---- pandas from here")[1].split("\n", 1)[1], G)
    return G


def run_cell(G, name, replace=None):
    src = open(NB + name).read()
    for a, b in (replace or {}).items():
        assert a in src, a
        src = src.replace(a, b)
    with contextlib.redirect_stdout(io.StringIO()):
        exec(src, G)
    return G
