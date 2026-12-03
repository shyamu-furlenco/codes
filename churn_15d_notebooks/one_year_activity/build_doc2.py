"""Clearer Google Doc (v2): plain-language headings, labels and 'how to read' notes. -> $OYA_DATA/doc_v2.html. Numbers from results.pkl."""
import os
import sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
exec(open(os.path.join(HERE, "build_doc.py")).read().split("H = []")[0])      # D, R, u, E, F, ACT, MSG, pop, out, N, table(), img(), esc
from labels import OUTCOME, OUTCOME_ORDER, JUL, BUCKET, BUCKET_HELP, SIGNAL, MESSAGE, JOURNEY_NAME, AREA

THEME, nR, nE = R["TH"], R["nR"], R["nE"]
H = []
add = H.append
read = lambda s: add(f'<p style="background:#f4f6f9;padding:6pt;"><b>How to read:</b> {s}</p>')
add("<html><head><meta charset='utf-8'></head><body style='font-family:Arial;font-size:10.5pt;'>")
add("<h1>Customers with us for 1+ year: what they do in the app, and who leaves</h1>")
add("<p><i>Period: 1 July to 1 December 2026. App activity from MoEngage; rentals, returns and payments from our order system. Built 3 Dec 2026.</i></p>")

# ---------------- key terms
add("<h2>Key terms used in this doc</h2>")
terms = pd.DataFrame([
    ("1-year+ customers", f"{N:,} customers who were renting from us on 1 July 2026 and had first rented at least a year before that."),
    ("Paying on 1 Jul", "On 1 July they had at least one item with rent paid up to date."),
    ("Not paying on 1 Jul", "On 1 July every item they held was overdue (rent not paid by its due date)."),
    ("Stayers", "Still renting and paying on 1 December (includes those who returned a few items but kept the rest)."),
    ("Leavers", "Returned their items and left between 1 July and 1 December."),
    ("Stopped paying", "Still have our items on 1 December but have not paid for 30+ days."),
    ("Last 30 days / a month earlier", "For leavers: the 30 days before they left, and the 30 days before that. Stayers and Stopped paying "
                                       "are measured over the same weeks, so every group is compared on the same number of days."),
], columns=["Term", "What it means"])
add(table(terms, [120, 350]))

# ---------------- in short
stay = out.get("still renting, paying", 0) + out.get("still renting, paying (returned some items)", 0)
left, unpaid = out.get("left: returned their items", 0), out.get("still renting, unpaid 30+ days", 0)
BC = R["BUCKET_COUNTS"]
share_noapp = (BC.loc["no app use"] / BC.drop(index=["left", "no app data"]).sum())
LN = R["LEAVE_NEXT"].mean(axis=1)
t = THEME.set_index("theme")
fr = lambda j, a, b: (int(F[(F.journey == j) & (F.step == a)].customers.iloc[0]), int(F[(F.journey == j) & (F.step == b)].customers.iloc[0]))
ren, ret, shp = fr("Renewal", 1, 5), fr("Return", 1, 6), fr("Shopping", 1, 5)
add("<h2>In short</h2><ul>")
add(f"<li><b>Where they went:</b> of {N:,} customers, <b>{stay:,} ({100 * stay / N:.0f}%)</b> are still renting and paying on 1 December, "
    f"<b>{left:,} ({100 * left / N:.0f}%)</b> returned their items and left, and <b>{unpaid:,} ({100 * unpaid / N:.0f}%)</b> still have our items "
    f"but stopped paying. Most of those who stopped paying were already not paying on 1 July.</li>")
add(f"<li><b>App use:</b> in any month, <b>{share_noapp.min() * 100:.0f}-{share_noapp.max() * 100:.0f}%</b> of customers did not open the app at all.</li>")
add(f"<li><b>Biggest warning sign:</b> of customers who looked at returning in a month, <b>{LN.get('return flow', 0):.0f}%</b> left by the next month. "
    f"Of customers who only renewed or paid, <b>{LN.get('renew & pay only', 0):.0f}%</b> did.</li>")
add(f"<li><b>Journeys:</b> {100 * ren[1] / ren[0]:.0f}% of customers who start a renewal finish it; {100 * ret[1] / ret[0]:.0f}% of those who open the "
    f"return pages submit a return; {100 * shp[1] / shp[0]:.0f}% of those who browse products place an order.</li>")
add(f"<li><b>Stayers do more:</b> placing new orders ({t.at['Placed a new order', 'stayer %']}% vs {t.at['Placed a new order', 'leaver %']}% of leavers), "
    f"merging plans ({t.at['Merged plans into one (CTD)', 'stayer %']}% vs {t.at['Merged plans into one (CTD)', 'leaver %']}%), "
    f"accepting autopay ({t.at['Accepted autopay', 'stayer %']}% vs {t.at['Accepted autopay', 'leaver %']}%). The gap is there a month earlier too.</li>")
add(f"<li><b>Leavers do more, mostly in their last month:</b> chatbot ({t.at['Used the chatbot', 'leaver %']}% vs {t.at['Used the chatbot', 'stayer %']}%), "
    f"help centre ({t.at['Visited the help centre', 'leaver %']}% vs {t.at['Visited the help centre', 'stayer %']}%), disputes or queries "
    f"({t.at['Raised a dispute or a query', 'leaver %']}% vs {t.at['Raised a dispute or a query', 'stayer %']}%), switching autopay off. "
    f"Already higher a month before they leave: the FAQ page ({t.at['Read the FAQ page', 'leaver % month earlier']}% vs "
    f"{t.at['Read the FAQ page', 'stayer % month earlier']}%) and the return pages ({t.at['Opened the return pages (part of leaving)', 'leaver % month earlier']}% vs "
    f"{t.at['Opened the return pages (part of leaving)', 'stayer % month earlier']}%).</li>")
add(f"<li><b>Customers who stopped paying go silent:</b> {ACT.at['still renting, unpaid 30+ days', 'no_app_use_pct']:.0f}% of them did not open the app once.</li>")
add("</ul>")

# ---------------- 1
add("<h2>1. Where the customers went between 1 July and 1 December</h2>")
read("start on the left with all 70,006 customers. The middle column splits them by whether they were paying on 1 July. The right column "
     "shows where they are on 1 December. The width of each band is the number of customers.")
add(img("v2_c1.png"))
o = R["STATUS_X_OUTCOME"].rename(index=JUL, columns=OUTCOME).T.reindex(OUTCOME_ORDER)
o["Total customers"] = o.sum(axis=1)
o["Share of all"] = (100 * o["Total customers"] / N).round(1).astype(str) + "%"
o = o.reset_index().rename(columns={"outcome_dec1": "Status on 1 Dec 2026", "index": "Status on 1 Dec 2026",
                                    "Paying on 1 Jul": "Were paying on 1 Jul 2026", "Not paying on 1 Jul": "Were NOT paying on 1 Jul 2026"})
read("each row is where customers are on 1 December. The two middle columns split that row by whether they were paying on 1 July. "
     "Example: of the 34,340 still renting and paying, 32,439 were already paying in July and 1,901 caught up after being behind.")
add(table(o[["Status on 1 Dec 2026", "Were paying on 1 Jul 2026", "Were NOT paying on 1 Jul 2026", "Total customers", "Share of all"]],
          [170, 80, 80, 70, 60], num_cols=("Were paying on 1 Jul 2026", "Were NOT paying on 1 Jul 2026", "Total customers", "Share of all")))
add("<ul><li><b>Left, then came back</b>: they returned everything and later rented again.</li>"
    "<li><b>Not paying on 1 Jul</b>: 10,750 of these 15,060 still have not paid in December. They are mostly abandoned accounts, not active renters.</li></ul>")

# ---------------- 2
add("<h2>2. What customers did in the app each month</h2>")
add("<p>Every customer is put into <b>one group per month</b>, based on the most telling thing they did in the app that month "
    "(checked in this order):</p>")
grp = pd.DataFrame([(v, BUCKET_HELP[v]) for v in BUCKET.values()], columns=["Group", "What the customer did that month"])
add(table(grp, [140, 330]))
read("each vertical bar is one month; its blocks are the groups above. The coloured bands show how many customers moved from one group "
     "in one month to another group in the next month. The dark block at the bottom grows as customers leave.")
add(img("v2_c2.png"))
bc = BC.rename(index=BUCKET)
bc.columns = ["July", "August", "September", "October", "November"]
read("number of customers in each group in each month.")
add(table(bc.reset_index().rename(columns={"index": "Group"}), [150, 62, 62, 62, 62, 62], num_cols=tuple(bc.columns)))
add("<h3>Who leaves next month</h3>")
read("for each group, the share of its customers who had left by the following month. Customers who looked at returning are about "
     "8 times as likely to leave next month as those who only renewed or paid.")
add(img("v2_c4.png", 400))
ln = R["LEAVE_NEXT"].rename(index=BUCKET)
ln.columns = ["Left by Aug (from July group)", "Left by Sep (from Aug group)", "Left by Oct (from Sep group)", "Left by Nov (from Oct group)"]
add(table((ln.astype(str) + "%").reset_index().rename(columns={"index": "Group this month"}), [150, 80, 80, 80, 80], num_cols=tuple(ln.columns)))
add("<h3>Does July behaviour predict December?</h3>")
jo = R["JUL_TO_OUT"].copy()
jo["Still renting, paying (all)"] = jo.get("still renting, paying", 0) + jo.get("still renting, paying (returned some items)", 0)
jo = jo.drop(columns=["still renting, paying", "still renting, paying (returned some items)"], errors="ignore")
jo = jo.rename(columns=OUTCOME, index=BUCKET)
jo = jo.reset_index().rename(columns={"2026-07": "Group in July", "customers": "Customers"})
cols = ["Group in July", "Customers", "Still renting, paying (all)", "Has items, stopped paying (30+ days)", "Left: returned the items",
        "Left, then came back", "Left: bought the items"]
read("each row is a July group; the other columns show what share of that group is in each status on 1 December. Each row adds up to "
     "about 100%. Example: of 9,681 customers who looked at returning in July, 35.9% had returned their items and left by December.")
add(table(jo[cols].round(1), [110, 60, 70, 75, 70, 60, 60], num_cols=tuple(cols[1:])))

# ---------------- 3
add("<h2>3. How far customers get in each app journey</h2>")
read("the top bar of each funnel is everyone who started that journey between 1 July and 1 December; each bar below is how many reached "
     "that step. The % is the share of those who started.")
add(img("v2_c3.png"))
seq = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fj = F[F["journey"].isin(seq)].copy()
fj["journey"] = fj["journey"].map(lambda j: JOURNEY_NAME.get(j, j))
fj = fj.rename(columns={"journey": "Journey", "step": "Step", "what": "What the customer did", "customers": "Customers",
                        "% of step 1": "% of those who started"})
add(table(fj[["Journey", "Step", "What the customer did", "Customers", "% of those who started"]], [110, 35, 160, 75, 90],
          num_cols=("Step", "Customers", "% of those who started")))
tp = F[~F["journey"].isin(seq)].rename(columns={"journey": "Area", "what": "What the customer did", "customers": "Customers",
                                                 "% of app customers": "% of customers with app data"})
add("<p><b>Other touchpoints</b> (not step-by-step journeys, so shown as reach only):</p>")
add(table(tp[["Area", "What the customer did", "Customers", "% of customers with app data"]], [110, 170, 80, 110],
          num_cols=("Customers", "% of customers with app data")))

# ---------------- 4
add("<h2>4. What stayers do differently from leavers</h2>")
read(f"we compare <b>Leavers</b> ({nR['leaver']:,}) in the 30 days before they left with <b>Stayers</b> ({nR['stayer']:,}) and customers who "
     f"<b>Stopped paying</b> ({nR['unpaid']:,}) over the same weeks. Bars = last 30 days; the small tick marks = the 30 days before that "
     "(a month earlier). If the gap is there a month earlier too, it is an early warning, not just part of leaving. "
     "Each behaviour combines related app screens (full list of screens in Appendix B).")
add(img("v2_c5.png"))
for side, title in [("stay", "Things stayers do more"), ("leave", "Things leavers do more")]:
    x = THEME[THEME["side"] == side].copy()
    x = x.sort_values("stayer %" if side == "stay" else "leaver %", ascending=False)
    x = x[["theme", "stayer %", "leaver %", "unpaid %", "stayer % month earlier", "leaver % month earlier", "verdict"]]
    x.columns = ["Behaviour", "Stayers % (last 30 days)", "Leavers % (last 30 days)", "Stopped paying % (last 30 days)",
                 "Stayers % (a month earlier)", "Leavers % (a month earlier)", "What it tells us"]
    add(f"<h3>{title}</h3>")
    add(table(x, [130, 50, 50, 55, 50, 50, 95], num_cols=tuple(x.columns[1:6])))
add("<ul><li><b>Early warning</b> = leavers do it more already a month before leaving; <b>only in their last month</b> = it rises "
    "as part of leaving.</li><li>Return pages and the dues page are part of the leaving process itself, so they confirm a decision "
    "rather than predict it.</li></ul>")

# ---------------- 5
add("<h2>5. How active each group is, and which of our messages reach them</h2>")
act = ACT.rename(index=OUTCOME).reindex(OUTCOME_ORDER).reset_index()
act.columns = ["Status on 1 Dec 2026", "Customers (with app data)", "Did not open the app at all (%)", "Typical days in the app per month",
               "Average days in the app per month"]
read("days in the app are counted only while the customer was with us; 'typical' is the middle customer (median).")
add(table(act, [160, 75, 80, 80, 80], num_cols=tuple(act.columns[1:])))
msg = MSG.rename(index=MESSAGE).reset_index()
msg.columns = ["Message we sent", "Stayers (%)", "Leavers (%)", "Stopped paying (%)"]
read("share of each group who received at least one of these messages between 1 July and 1 December. These are messages we sent, "
     "so they are not counted as customer activity anywhere in this doc.")
add(table(msg, [170, 90, 90, 100], num_cols=("Stayers (%)", "Leavers (%)", "Stopped paying (%)")))

# ---------------- appendix A: every screen
add("<h2>Appendix A. Every app screen and action (customer activity), 1 July - 1 December 2026</h2>")
read(f"{len(E)} app events, most used first. 'Used by' = share of the {N:,} customers with app data who did it at least once. The "
     "Stayers / Leavers / Stopped paying columns use the same 30-day comparison as section 4. 'Stayers vs leavers' above 1 = more common "
     "in stayers, below 1 = more common in leavers.")
ea = E.copy()
ea["Area"] = ea["family"].map(AREA).fillna(ea["family"])
ea["What it tells us"] = ea["signal"].map(SIGNAL) + ea["circular for leavers"].map({True: " (part of leaving)", False: ""})
ea = ea.reset_index().rename(columns={"index": "App event (MoEngage name)", "% of app customers": "Used by (%)",
                                      "days per customer who did it": "Days used (avg)", "stayer % (30 d)": "Stayers %",
                                      "leaver % (30 d)": "Leavers %", "unpaid % (30 d)": "Stopped paying %",
                                      "stayer vs leaver (x)": "Stayers vs leavers"})
ea = ea[["App event (MoEngage name)", "Area", "Used by (%)", "Stayers %", "Leavers %", "Stopped paying %", "Stayers vs leavers", "What it tells us"]]
add(table(ea, [125, 70, 40, 40, 40, 45, 45, 75], num_cols=("Used by (%)", "Stayers %", "Leavers %", "Stopped paying %", "Stayers vs leavers")))

# ---------------- appendix B: behaviours -> screens, method
add("<h2>Appendix B. Which app screens make up each behaviour</h2>")
bt = THEME[["theme", "events"]].rename(columns={"theme": "Behaviour", "events": "App events included (customer did any of them)"})
add(table(bt, [150, 320]))
add("<h2>Appendix C. How the numbers were made (and kept honest)</h2><ul>")
add("<li><b>Who is included:</b> held at least one rental item at the start of 1 July 2026 and first rented 365+ days before. An internal "
    "test account is left out.</li>")
add("<li><b>Status on 1 December:</b> from the items each customer holds on 1 December, the items that left them, their return "
    "requests and full-return records. 'Paying' = rent paid up to at most 30 days before 1 December.</li>")
add("<li><b>App activity:</b> each event is counted once per customer per day, so screens that load several times in one visit don't "
    "inflate the numbers. A leaver's activity stops the day before they left. Dates are India time.</li>")
add("<li><b>Fair comparison:</b> leavers, stayers and customers who stopped paying are compared over the same number of days in the "
    "same weeks. A difference is only reported if it holds after allowing for testing hundreds of events at once.</li>")
add("<li><b>Messages we sent</b> (email, SMS, push) are shown separately and never counted as activity.</li>")
add(f"<li><b>Limits:</b> app data starts 27 June 2026; {N - pop['  with a MoEngage id (app data)']:,} customers have no app id and appear "
    "only in the status numbers; event details (e.g. which FAQ, which dispute reason) are not used.</li></ul>")
add("</body></html>")
open(D + "doc_v2.html", "w").write("\n".join(H))
print("doc_v2.html", round(os.path.getsize(D + "doc_v2.html") / 1e6, 2), "MB")
