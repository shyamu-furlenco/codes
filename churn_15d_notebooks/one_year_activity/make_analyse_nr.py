"""Write analyse_nr.py: analyse.py for the NEVER-RETURNED doc.
Population = 1yr+ customers active on 1-Jul-2026 who never placed a return request (any state, all time) and still hold items on 1-Dec.
Groups: 'stayer' = never requested + still paying, 'unpaid' = never requested + stopped paying 30+ days, 'leaver' = 1yr+ customers who
returned their items and left (comparison group, unchanged). Funnels, monthly groups, reach and activity use the population only."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "analyse.py")).read()


def rep(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)


rep('u["group"] = u["outcome_dec1"].map(GROUP).fillna("other")',
    'u["group"] = u["outcome_dec1"].map(GROUP).fillna("other")\n'
    'ra = pd.read_pickle(D + "returns_all.pkl")\n'
    'u["never_requested"] = ~u["user_id"].isin(set(ra["user_id"]))\n'
    'u["group"] = np.select([u["never_requested"] & (u["outcome_dec1"] == "still renting, paying"),\n'
    '                        u["never_requested"] & (u["outcome_dec1"] == "still renting, unpaid 30+ days"),\n'
    '                        u["outcome_dec1"] == "left: returned their items"], ["stayer", "unpaid", "leaver"], "other")\n'
    'POP = u[u["never_requested"] & (u["items_dec1"] > 0)].copy()\n'
    'popset = set(POP["user_id"])\n'
    'evP = ev[ev["user_id"].isin(popset)]')
rep('pop = {"active 1yr+ customers on 1 Jul": len(u), "  with a MoEngage id (app data)": int(u["has_moe"].sum()),\n'
    '       "  used the app at least once (1 Jul - 1 Dec)": int(u["user_id"].isin(ev["user_id"]).sum())}',
    'pop = {"active 1yr+ customers on 1 Jul": len(u), "never placed a return request": int(u["never_requested"].sum()),\n'
    '       "never requested, still hold items on 1 Dec": len(POP), "  with a MoEngage id (app data)": int(POP["has_moe"].sum()),\n'
    '       "  used the app at least once (1 Jul - 1 Dec)": int(POP["user_id"].isin(ev["user_id"]).sum())}')
rep('users_by_event = ev.groupby("event")["user_id"].apply(set)', 'users_by_event = evP.groupby("event")["user_id"].apply(set)')
rep('B = pd.DataFrame(index=u["user_id"])', 'B = pd.DataFrame(index=POP["user_id"])')
rep('zip(u["user_id"], u["left_day"], u["has_moe"])', 'zip(POP["user_id"], POP["left_day"], POP["has_moe"])')
rep('allu = ev.groupby("event")', 'allu = evP.groupby("event")')
rep('ACT = (u[u["has_moe"]].groupby("outcome_dec1")', 'ACT = (u[u["has_moe"] & u["group"].isin(["stayer", "unpaid", "leaver"])].groupby("group")')
rep('"nR": nR, "nE": nE, "B": B, "TH": TH}, D + "results.pkl")', '"nR": nR, "nE": nE, "B": B, "TH": TH, "POP_N": len(POP)}, D + "results_nr.pkl")')
rep('E.rename_axis("event").to_csv(D + "events_all.csv")', 'E.rename_axis("event").to_csv(D + "events_nr.csv")')
open(os.path.join(HERE, "analyse_nr.py"), "w").write(s)
print("analyse_nr.py written")
