import pandas as pd
raw = {n: pd.read_pickle(f"data/{n}.pkl") for n in ["upsell", "buyout", "renewal", "long_renewal", "overdue", "replacement", "dispute",
                                                     "late_fee", "concern", "swap", "relocation"]}
mandates = pd.read_pickle("data/mandates.pkl"); tickets = pd.read_pickle("data/tickets.pkl"); nps = pd.read_pickle("data/nps.pkl")
