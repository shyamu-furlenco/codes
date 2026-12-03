"""Google Doc (HTML) for customers who NEVER returned anything, with us 1+ year, still holding items. -> $OYA_DATA/doc_nr.html"""
import os
import sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
exec(open(os.path.join(HERE, "build_doc.py")).read().split("H = []")[0])      # D, u, table(), img(), esc, f0 (R etc. replaced below)
from labels import BUCKET, BUCKET_HELP, MESSAGE, JOURNEY_NAME, AREA

R = pd.read_pickle(D + "results_nr.pkl")
E, F, ACT, MSG, pop = R["E"], R["F"] if "F" in R else R["FUNNELS"], R["ACT"], R["MSG"], R["pop"]
F = R["FUNNELS"]
THM, nR, nE = R["TH"], R["nR"], R["nE"]
sx = pd.read_pickle(D + "nr_status.pkl")
jstop = pd.read_pickle(D + "nr_july_stop.pkl")
N_ALL, N_NR, N_POP, N_APP = pop["active 1yr+ customers on 1 Jul"], pop["never placed a return request"], pop["never requested, still hold items on 1 Dec"], \
    pop["  with a MoEngage id (app data)"]
n_pay, n_unp = int(sx["Still paying on 1 Dec"].sum()), int(sx["Stopped paying (30+ days) on 1 Dec"].sum())
n_leave = 15037
VERD = {"More common in stayers": "More common in never-returners", "More in stayers (last month only)": "More in never-returners (last month only)",
        "Early warning: higher in leavers a month+ before": "Higher in leavers, already a month+ before leaving",
        "Higher in leavers only in their last month": "Higher in leavers only in their last month", "No real difference": "No real difference"}
SIG = {"stayers more (also a month earlier)": "More common in never-returners", "stayers more (last 30 days only)": "More in never-returners (last month only)",
       "leavers more (also a month earlier)": "Higher in leavers, already a month+ before leaving",
       "leavers more (last 30 days only)": "Higher in leavers only in their last month", "no difference": "No real difference",
       "too rare": "Too few customers to tell"}

H = []
add = H.append
read = lambda s: add(f'<p style="background:#f4f6f9;padding:6pt;"><b>How to read:</b> {s}</p>')
add("<html><head><meta charset='utf-8'></head><body style='font-family:Arial;font-size:10.5pt;'>")
add("<h1>Customers who never returned anything (with us 1+ year): what they do in the app</h1>")
add("<p><i>Period: 1 July to 1 December 2026. App activity from MoEngage; rentals, returns and payments from our order system. Built 3 Dec 2026.</i></p>")

add("<h2>Key terms used in this doc</h2>")
add(table(pd.DataFrame([
    ("Never-returners", f"{N_POP:,} customers who had been with us 1+ year and were renting on 1 July 2026, have NEVER placed a return request "
                        "(not even one they later cancelled), and still have our items on 1 December 2026."),
    ("Never returned, paying", f"{n_pay:,} never-returners whose rent is paid up to date on 1 December."),
    ("Never returned, stopped paying", f"{n_unp:,} never-returners who still have our items but have not paid for 30+ days on 1 December."),
    ("Leavers (comparison group)", f"{n_leave:,} customers, also with us 1+ year and renting on 1 July, who returned their items and left by 1 December."),
    ("Paying on 1 Jul", "On 1 July they had at least one item with rent paid up to date."),
    ("Last 30 days / a month earlier", "For leavers: the 30 days before they left, and the 30 days before that. Never-returners are measured over the "
                                       "same weeks, so both groups are compared on the same number of days. The 'month earlier' numbers are the "
                                       "fairer comparison, because a leaver's last 30 days is when they are already leaving."),
], columns=["Term", "What it means"]), [130, 340]))

# ---------------- who is in
add("<h2>Who is in this analysis</h2>")
read("start at the top with everyone who has ever rented from us. Each bar keeps only the customers who pass one more rule; the grey line "
     "under a bar says who was left out at that step and why.")
bars = [(f"Everyone who has ever rented from us:  469,355", "#08519c", 0, "white"),
        ("Left out: 219,501 who started renting after 1 Jul 2025 (less than a year with us)", None, 0, None),
        (f"Started renting on or before 1 Jul 2025:  247,414", "#2171b5", 30, "white"),
        ("Left out: 177,408 who had already returned, bought or cancelled all their items before 1 Jul 2026", None, 0, None),
        (f"Still had at least one item on 1 Jul 2026:  {N_ALL:,}", "#4292c6", 60, "white"),
        (f"Left out: {N_ALL - N_NR:,} who placed at least one return request (even one later cancelled)", None, 0, None),
        (f"Never placed a return request:  {N_NR:,}", "#6baed6", 90, "white"),
        (f"Left out: {N_NR - N_POP:,} who no longer have our items on 1 Dec (bought them, or items collected)", None, 0, None),
        (f"Still have our items on 1 Dec:  {N_POP:,}", "#9ecae1", 115, "#08306b"),
        (f"= everyone in this doc. {N_POP - N_APP:,} have no app data and appear only in sections 1 and 2", None, 0, None),
        (f"Have app data:  {N_APP:,}", "#c6dbef", 140, "#08306b")]
for t, bg, ind, fg in bars:
    if bg:
        add(f'<p style="background:{bg};color:{fg};text-align:center;font-weight:bold;font-size:11pt;margin-left:{ind}pt;margin-right:{ind}pt;'
            f'padding:4pt;">{esc(t)}</p>')
    else:
        add(f'<p style="text-align:center;font-style:italic;font-size:9pt;color:#555555;">{esc(t)}</p>')
add(f"<p><b>The {N_POP:,} split into:</b> {n_pay:,} Never returned, paying and {n_unp:,} Never returned, stopped paying. "
    f"They are compared with {n_leave:,} Leavers (customers from the same {N_ALL:,} who returned their items and left).</p>")
add("<p><b>Not included at all:</b> UNLMTD and outright-purchase customers (rental customers only), and an internal test account.</p>")
add("<h3>Which customers each section uses</h3>")
add(table(pd.DataFrame([
    ("1. Paying in July vs December", f"All {N_POP:,}", "Based on rentals and payments, no app data needed"),
    ("2. What they did in the app each month", f"All {N_POP:,}", "Customers without app data are shown as 'No app data'"),
    ("3. Journeys and 5. Activity", f"{N_APP:,} with app data", f"{N_POP - N_APP:,} have no app id, so their app use is unknown"),
    ("4. Never-returners vs leavers (last 30 days)", f"{nR['stayer']:,} paying, {nR['unpaid']:,} stopped paying, {nR['leaver']:,} Leavers",
     "Need app data; Leavers must have left on or after 31 Jul so a full 30 days of app data exists"),
    ("4. 'A month earlier' columns", f"{nE['stayer']:,} paying, {nE['unpaid']:,} stopped paying, {nE['leaver']:,} Leavers",
     "Need 60 days of app data before the leaving day (or the matching day)"),
], columns=["Doc section", "Customers used", "Why these customers"]), [150, 150, 170]))

# ---------------- in short
BC = R["BUCKET_COUNTS"]
withapp = BC.drop(index=["left", "no app data"]).sum()
noapp = BC.loc["no app use"] / withapp
t = THM.set_index("theme")
ren = F[F.journey == "Renewal"]
paid_jul = int(sx.loc["Paying on 1 Jul"].sum())
stop_from_paying = int(sx.at["Paying on 1 Jul", "Stopped paying (30+ days) on 1 Dec"])
add("<h2>In short</h2><ul>")
add(f"<li><b>Who they are:</b> {N_POP:,} customers ({100 * N_POP / N_ALL:.0f}% of all {N_ALL:,} customers with us 1+ year) have never asked to "
    f"return anything and still have our items. <b>{n_pay:,} ({100 * n_pay / N_POP:.0f}%)</b> are paying; <b>{n_unp:,}</b> have stopped paying.</li>")
add(f"<li><b>The non-payers were already non-payers in July:</b> {int(sx.at['Not paying on 1 Jul', 'Stopped paying (30+ days) on 1 Dec']):,} of the "
    f"{n_unp:,} were already not paying on 1 July. Of the {paid_jul:,} who were paying in July, only <b>{stop_from_paying:,} "
    f"({100 * stop_from_paying / paid_jul:.1f}%)</b> stopped by December.</li>")
add(f"<li><b>Quiet in the app:</b> in any month <b>{noapp.min() * 100:.0f}-{noapp.max() * 100:.0f}%</b> of them (with app data) did not open the app; "
    f"those who do mostly renew and pay ({100 * ren['customers'].iloc[-1] / ren['customers'].iloc[0]:.0f}% of renewals they start are finished).</li>")
add(f"<li><b>Compared with leavers a month before leaving</b> (the fair comparison), never-returners use help much less: chatbot "
    f"{t.at['Used the chatbot', 'stayer % month earlier']}% vs {t.at['Used the chatbot', 'leaver % month earlier']}%, help centre "
    f"{t.at['Visited the help centre', 'stayer % month earlier']}% vs {t.at['Visited the help centre', 'leaver % month earlier']}%, return pages "
    f"{t.at['Opened the return pages (part of leaving)', 'stayer % month earlier']}% vs {t.at['Opened the return pages (part of leaving)', 'leaver % month earlier']}%, "
    f"buy-out pages {t.at['Looked at buying the items (buy-out)', 'stayer % month earlier']}% vs {t.at['Looked at buying the items (buy-out)', 'leaver % month earlier']}%.</li>")
add(f"<li><b>They accept autopay more:</b> {t.at['Accepted autopay', 'stayer % month earlier']}% vs {t.at['Accepted autopay', 'leaver % month earlier']}% of leavers "
    f"a month before leaving.</li>")
add(f"<li><b>Never-returners who stopped paying go silent:</b> {ACT.at['unpaid', 'no_app_use_pct']:.0f}% of them did not open the app once.</li>")
add("</ul>")

# ---------------- 1
add("<h2>1. Paying in July vs December</h2>")
read("start on the left with all never-returners. The middle column splits them by whether they were paying on 1 July; the right column by "
     "whether they are paying on 1 December. Band width = number of customers.")
add(img("nr_c1.png"))
s1 = sx.copy()
s1["Total"] = s1.sum(axis=1)
s1.loc["Total"] = s1.sum()
s1 = s1.reset_index().rename(columns={"jul": "Status on 1 Jul 2026", "index": "Status on 1 Jul 2026",
                                      "Still paying on 1 Dec": "Still paying on 1 Dec 2026", "Stopped paying (30+ days) on 1 Dec": "Stopped paying on 1 Dec 2026"})
read(f"each row is their status on 1 July, the columns their status on 1 December. Example: of {paid_jul:,} paying in July, "
     f"{int(sx.at['Paying on 1 Jul', 'Still paying on 1 Dec']):,} are still paying and {stop_from_paying:,} stopped.")
add(table(s1, [150, 110, 110, 80], num_cols=tuple(s1.columns[1:])))

# ---------------- 2
add("<h2>2. What never-returners did in the app each month</h2>")
add("<p>Every customer is put into <b>one group per month</b>, based on the most telling thing they did in the app that month (checked in this order):</p>")
add(table(pd.DataFrame([(v, BUCKET_HELP[v]) for k, v in BUCKET.items() if k != "left"], columns=["Group", "What the customer did that month"]),
          [140, 330]))
read("each vertical bar is one month; its blocks are the groups above. The coloured bands show how many customers moved from one group in one "
     "month to another group in the next.")
add(img("nr_c2.png"))
bc = BC.drop(index=["left"]).rename(index=BUCKET)
bc.columns = ["July", "August", "September", "October", "November"]
add(table(bc.reset_index().rename(columns={"index": "Group"}), [150, 62, 62, 62, 62, 62], num_cols=tuple(bc.columns)))
add("<h3>Does July app behaviour predict who stops paying?</h3>")
read(f"only never-returners who were paying on 1 July ({paid_jul:,}). For each July group, the share who had stopped paying by 1 December. "
     "Differences are small: very few of them stop paying whatever they do in the app.")
add(img("nr_c3.png", 400))
js = jstop.rename(index=BUCKET).reset_index().rename(columns={"bucket": "Group in July", "customers": "Customers (paying on 1 Jul)",
                                                               "still renting, unpaid 30+ days": "Stopped paying by 1 Dec (%)"})
add(table(js[["Group in July", "Customers (paying on 1 Jul)", "Stopped paying by 1 Dec (%)"]], [170, 120, 120],
          num_cols=("Customers (paying on 1 Jul)", "Stopped paying by 1 Dec (%)")))

# ---------------- 3
add("<h2>3. How far never-returners get in each app journey</h2>")
read("the top bar of each funnel is every never-returner who started that journey between 1 July and 1 December; each bar below is how many reached "
     "that step. The % is the share of those who started.")
add(img("nr_c4.png"))
seq = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
fj = F[F["journey"].isin(seq)].copy()
fj["journey"] = fj["journey"].map(lambda j: JOURNEY_NAME.get(j, j))
fj = fj.rename(columns={"journey": "Journey", "step": "Step", "what": "What the customer did", "customers": "Customers", "% of step 1": "% of those who started"})
add(table(fj[["Journey", "Step", "What the customer did", "Customers", "% of those who started"]], [110, 35, 160, 75, 90],
          num_cols=("Step", "Customers", "% of those who started")))
add("<p>Never-returners can still open the return pages without placing a request; the return journey above shows how far they got before stopping.</p>")
tp = F[~F["journey"].isin(seq)].rename(columns={"journey": "Area", "what": "What the customer did", "customers": "Customers",
                                                 "% of app customers": "% of never-returners with app data"})
add("<p><b>Other touchpoints</b> (not step-by-step journeys, so shown as reach only):</p>")
add(table(tp[["Area", "What the customer did", "Customers", "% of never-returners with app data"]], [110, 170, 80, 110],
          num_cols=("Customers", "% of never-returners with app data")))

# ---------------- 4
add("<h2>4. What never-returners do differently from leavers</h2>")
read(f"Leavers ({nR['leaver']:,}) in the 30 days before they left vs Never returned, paying ({nR['stayer']:,}) and Never returned, stopped paying "
     f"({nR['unpaid']:,}) over the same weeks. Bars = last 30 days; tick marks = the 30 days before that (a month earlier). A leaver's last 30 days "
     "is the leaving period itself, so the 'a month earlier' numbers are the fairer comparison. Each behaviour combines related app screens (Appendix B).")
add(img("nr_c5.png"))
cols = ["theme", "stayer %", "unpaid %", "leaver %", "stayer % month earlier", "leaver % month earlier", "verdict"]
names = ["Behaviour", "Never returned, paying % (last 30 days)", "Never returned, stopped paying % (last 30 days)", "Leavers % (last 30 days)",
         "Never returned, paying % (a month earlier)", "Leavers % (a month earlier)", "What it tells us"]
for flag, title in [(True, "Things never-returners do more"), (False, "Things leavers do more")]:
    x = THM[(THM["stayer %"] > THM["leaver %"]) == flag].sort_values("leaver %" if not flag else "stayer %", ascending=False)[cols].copy()
    x["verdict"] = x["verdict"].map(VERD)
    x.columns = names
    add(f"<h3>{title}</h3>")
    add(table(x, [125, 50, 55, 50, 55, 50, 85], num_cols=tuple(names[1:6])))

# ---------------- 5
add("<h2>5. How active each group is, and which of our messages reach them</h2>")
act = ACT.rename(index={"stayer": "Never returned, paying", "unpaid": "Never returned, stopped paying", "leaver": "Leavers"}).reset_index()
act.columns = ["Group", "Customers (with app data)", "Did not open the app at all (%)", "Typical days in the app per month",
               "Average days in the app per month"]
read("days in the app are counted only while the customer was with us; 'typical' is the middle customer (median).")
add(table(act, [160, 75, 80, 80, 80], num_cols=tuple(act.columns[1:])))
msg = MSG.rename(index=MESSAGE).reset_index()
msg.columns = ["Message we sent", "Never returned, paying (%)", "Leavers (%)", "Never returned, stopped paying (%)"]
read("share of each group who received at least one of these messages between 1 July and 1 December. These are messages we sent, so they are "
     "never counted as customer activity.")
add(table(msg, [160, 100, 90, 120], num_cols=tuple(msg.columns[1:])))

# ---------------- appendices
add("<h2>Appendix A. Every app screen and action, 1 July - 1 December 2026</h2>")
read(f"{len(E)} app events, most used first. 'Used by' = share of the {N_APP:,} never-returners with app data who did it at least once. The group "
     "columns use the same 30-day comparison as section 4. 'Never-returners vs leavers' above 1 = more common in never-returners.")
ea = E.copy()
ea["Area"] = ea["family"].map(AREA).fillna(ea["family"])
ea["What it tells us"] = ea["signal"].map(SIG) + ea["circular for leavers"].map({True: " (part of leaving)", False: ""})
ea = ea.reset_index().rename(columns={"index": "App event (MoEngage name)", "% of app customers": "Used by (%)", "stayer % (30 d)": "Never ret., paying %",
                                      "unpaid % (30 d)": "Never ret., stopped paying %", "leaver % (30 d)": "Leavers %",
                                      "stayer vs leaver (x)": "Never-returners vs leavers"})
ea = ea[["App event (MoEngage name)", "Area", "Used by (%)", "Never ret., paying %", "Never ret., stopped paying %", "Leavers %",
         "Never-returners vs leavers", "What it tells us"]]
add(table(ea, [120, 70, 40, 45, 50, 40, 50, 75], num_cols=tuple(ea.columns[2:7])))
add("<h2>Appendix B. Which app screens make up each behaviour</h2>")
add(table(THM[["theme", "events"]].rename(columns={"theme": "Behaviour", "events": "App events included (customer did any of them)"}), [150, 320]))
add("<h2>Appendix C. How the numbers were made</h2><ul>")
add("<li><b>Never-returners:</b> no rental return request of any kind (all time, including requests later cancelled) up to 1 December 2026; "
    "held at least one rental item at the start of 1 July 2026; first rented 365+ days before; still hold items on 1 December.</li>")
add("<li><b>Paying:</b> rent paid up to at most 30 days before the date. 'Not paying on 1 Jul' = every item held was overdue on 1 July.</li>")
add("<li><b>App activity:</b> counted once per customer per day; India time; messages we sent are kept apart. Never-returners and leavers are "
    "compared over the same number of days in the same weeks, and a difference is only reported if it holds after allowing for testing hundreds "
    "of events at once.</li>")
add("<li><b>Limits:</b> app data starts 27 June 2026; event details (e.g. which FAQ) are not used.</li></ul>")
add("</body></html>")
open(D + "doc_nr.html", "w").write("\n".join(H))
print("doc_nr.html", round(os.path.getsize(D + "doc_nr.html") / 1e6, 2), "MB")
