exec(open("t3.py").read().replace("import pickle; pickle.dump", "#"))
import pandas as pd, time
c = open("nb/c08.py").read(); G["app"] = pd.read_pickle("data/app.pkl")
exec(c.split("# ---- spark reads ----")[0], G); exec(c.split("# ---- pandas from here ----")[1], G)
import pickle; pickle.dump({x: G[x] for x in ["PART_A", "BY_WIN", "PART_B", "B", "ACT", "FAM", "EVS"]}, open("data/all.pkl", "wb"))
