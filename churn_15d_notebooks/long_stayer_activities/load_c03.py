import pandas as pd
D = "data/"
refreshed = pd.read_pickle(D + "refreshed.pkl").iloc[0, 0]
cohort = pd.read_pickle(D + "cohort.pkl"); items_now = pd.read_pickle(D + "items.pkl")
requests = pd.read_pickle(D + "returns.pkl"); full_req = pd.read_pickle(D + "full_req.pkl")
