"""'How the numbers are calculated' boxes, inserted right after existing 'How to read' paragraphs (anchors found in a .docx export).
usage: add_notes.py <export.docx> <clear|nr> -> JSON requests (bottom-up inserts, each followed by its label bolding)"""
import json
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd

exec(open(__file__.replace("add_notes.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
docx, kind = sys.argv[1], sys.argv[2]
D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
R = pd.read_pickle(D + ("results.pkl" if kind == "clear" else "results_nr.pkl"))
E, F, nR, nE = R["E"], R["FUNNELS"], R["nR"], R["nE"]
n_app = R["pop"]["  with a MoEngage id (app data)"]
c = E.loc["Chatbot Fired"]
cnt = lambda pct, n: round(pct * n / 100)
ren = F[F["journey"] == "Renewal"]["customers"].tolist()
L = "How the numbers are calculated: "

if kind == "clear":
    S, SL = "Stayers", "Stayers"
    notes = {
        "How to read: number of customers in each group in each month.":
            L + "each customer is in exactly one group per month (the first group in the list above that matches anything they did in the app "
                "that month), so every month adds up to all 70,006. Customers who left are counted in 'Had already left' from the month after they left.",
        "How to read: for each group, the share of its customers who had left":
            L + "for each month, % = customers in that group who had left by the 1st of the next month ÷ all customers in that group that month. "
                f"Example: of the {int(R['BUCKET_COUNTS'].at['return flow', '2026-07']):,} customers who looked at returning in July, "
                f"{R['LEAVE_NEXT'].iat[0, 0]}% had left by 1 August.",
        "How to read: each row is a July group":
            L + "% = customers of that July group who are in that status on 1 December ÷ all customers in that July group.",
        "How to read: the top bar of each funnel":
            L + f"'Customers' = customers with app data who did that step at least once between 1 July and 1 December (each customer counted once). "
                f"'% of those who started' = customers at that step ÷ customers at the journey's first step. Example (Renewal): {ren[-1]:,} reached "
                f"'renewal success' ÷ {ren[0]:,} who opened the renewals page = {100 * ren[-1] / ren[0]:.0f}%. In 'Other touchpoints', "
                f"'% of customers with app data' = customers ÷ {n_app:,}.",
    }
else:
    S, SL = "Never returned, paying", "paying never-returners"
    js = pd.read_pickle(D + "nr_july_stop.pkl")
    ex = js.loc["renew & pay only"]
    notes = {
        "How to read: each vertical bar is one month":
            L + "each never-returner is in exactly one group per month (the first group in the list above that matches anything they did in the "
                "app that month), so every month adds up to all 20,207. The 884 without app data are in 'No app data' every month.",
        "How to read: only never-returners who were paying on 1 July":
            L + "'Stopped paying by 1 Dec (%)' = customers in that July group who had not paid for 30+ days on 1 December ÷ all customers in that "
                f"July group (only those paying on 1 July). Example: {int(ex['customers']):,} 'Only renewed or paid' customers in July; "
                f"{round(ex['rate'] * ex['customers'])} of them stopped paying = {ex['still renting, unpaid 30+ days']}%.",
        "How to read: the top bar of each funnel":
            L + f"'Customers' = never-returners with app data who did that step at least once between 1 July and 1 December (each customer counted "
                f"once). '% of those who started' = customers at that step ÷ customers at the journey's first step. Example (Renewal): {ren[-1]:,} "
                f"reached 'renewal success' ÷ {ren[0]:,} who opened the renewals page = {100 * ren[-1] / ren[0]:.0f}%. In 'Other touchpoints', "
                f"'% of never-returners with app data' = customers ÷ {n_app:,}.",
    }

grp = (f"{S}: {nR['stayer']:,} customers with app data; Stopped paying: {nR['unpaid']:,}; Leavers: {nR['leaver']:,}")
notes["How to read: we compare Leavers" if kind == "clear" else "How to read: Leavers ("] = (
    L + f"each % = customers in the group who did the behaviour at least once in their window ÷ all customers in the group ({grp}). "
        "Leavers' window = the 30 days before the day they left. Everyone else's window = the 30 days before a reference day drawn from the "
        "Leavers' leaving dates, so all groups are measured over the same weeks. 'A month earlier' = days 31-60 before the same day "
        f"({nE['stayer']:,} / {nE['unpaid']:,} / {nE['leaver']:,} customers have enough app data for it). A customer counts once however often "
        "they did it, and a behaviour counts if they used any of its app screens (Appendix B). Example, 'Used the chatbot': "
        f"{cnt(c['leaver % (30 d)'], nR['leaver']):,} of {nR['leaver']:,} Leavers = {c['leaver % (30 d)']:.1f}%; "
        f"{cnt(c['stayer % (30 d)'], nR['stayer']):,} of {nR['stayer']:,} {SL} = {c['stayer % (30 d)']:.1f}%. "
        "'What it tells us' says whether the gap is real after testing all behaviours at once, and whether it was already there a month earlier.")
notes["How to read: days in the app are counted"] = (
    L + "'Did not open the app at all' = customers with no app activity on any day while they were with us (1 July to 1 December, or until the "
        "day they left) ÷ customers in the group with app data. 'Days in the app per month' = for each customer, the days on which they did "
        "anything in the app ÷ the days they were with us × 30; 'typical' is the middle customer (median), 'average' the mean. Example: active "
        "on 6 days out of the 153 days from 1 July to 1 December = 6 ÷ 153 × 30 = 1.2 days per month.")
col_g = "Stayers %" if kind == "clear" else "Never ret., paying %"
col_u = "Stopped paying %" if kind == "clear" else "Never ret., stopped paying %"
col_r = "Stayers vs leavers" if kind == "clear" else "Never-returners vs leavers"
who_used = "customers" if kind == "clear" else "never-returners"
notes["How to read: 341 app events"] = (
    L + f"(example: Chatbot Fired) 'Used by (%)' = {who_used} with app data who did the event at least once between 1 July and 1 December "
        f"÷ {n_app:,} = {int(c['customers (all, Jul-Nov)']):,} ÷ {n_app:,} = {c['% of app customers']:.1f}%. '{col_g}' = {SL} who did it in "
        f"their 30-day window ÷ {nR['stayer']:,} = {cnt(c['stayer % (30 d)'], nR['stayer']):,} ÷ {nR['stayer']:,} = {c['stayer % (30 d)']:.1f}%. "
        f"'{col_u}' = the same for the {nR['unpaid']:,} who stopped paying. 'Leavers %' = Leavers who did it in the 30 days before they left "
        f"÷ {nR['leaver']:,} = {cnt(c['leaver % (30 d)'], nR['leaver']):,} ÷ {nR['leaver']:,} = {c['leaver % (30 d)']:.1f}%. '{col_r}' = "
        f"'{col_g}' ÷ 'Leavers %' = {c['stayer % (30 d)']:.2f} ÷ {c['leaver % (30 d)']:.2f} = {c['stayer vs leaver (x)']:.2f} (above 1 = more common "
        "in the first group, below 1 = more common in Leavers, blank = no Leaver did it). 'Used by' covers 5 months and the group columns 30 days, "
        "so they are not comparable with each other. Each customer counts once per event; messages we sent are never counted.")

root = ET.fromstring(zipfile.ZipFile(docx).read("word/document.xml"))
i, anchors = 1, []
for el in root.find(W + "body"):
    n = block_len(el)
    if el.tag == W + "p":
        txt = "".join(t.text or "" for t in el.iter(W + "t"))
        for pre in notes:
            if txt.startswith(pre):
                anchors.append((i + n, pre))
    i += n
assert sorted(p for _, p in anchors) == sorted(notes), (sorted(p for _, p in anchors), sorted(notes))
u16 = lambda s: len(s.encode("utf-16-le")) // 2
req = []
for end, pre in sorted(anchors, reverse=True):
    note = notes[pre]
    p = end - 1                                     # before the anchor paragraph's newline
    req.append({"insertText": {"location": {"index": p}, "text": "\n" + note}})
    req.append({"updateTextStyle": {"range": {"startIndex": p + 1, "endIndex": p + 1 + u16(note)}, "textStyle": {"bold": False}, "fields": "bold"}})
    req.append({"updateTextStyle": {"range": {"startIndex": p + 1, "endIndex": p + 1 + u16(L.strip())}, "textStyle": {"bold": True}, "fields": "bold"}})
if kind == "clear":
    req.append({"replaceAllText": {"containsText": {"text": "'Used by' = share of the 70,006 customers with app data", "matchCase": True},
                                   "replaceText": f"'Used by' = share of the {n_app:,} customers with app data"}})
print(json.dumps(req, ensure_ascii=False))
print(len(anchors), "notes", file=sys.stderr)
