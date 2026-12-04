"""Google Doc (HTML) for July + August 2026 joiners: never-returned stayers vs churners. -> $JA_DATA/doc_ja.html"""
import os
import sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OYA = os.path.join(HERE, "..", "one_year_activity")
sys.path.insert(0, OYA)
exec(open(os.path.join(OYA, "build_doc.py")).read().split("H = []")[0])      # table(), img(), esc (uses D for images)
from labels import BUCKET, BUCKET_HELP, MESSAGE, JOURNEY_NAME, AREA
D = os.environ.get("JA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "ja")) + "/"
R = pd.read_pickle(D + "results_ja.pkl")
pop, E, THM, F, ACT, MSG = R["pop"], R["E"], R["TH"], R["FUNNELS"], R["ACT"], R["MSG"]
G, NA, N30, N60 = pop["groups"], pop["app"], pop["N30"], pop["N60"]
END = pop["data_end"]
n_all, n_ch, n_st, n_un, n_ot = pop["joiners"], G["churner"], G["stayer"], G["unpaid"], G["other"]
n_cmp, n_app = n_ch + n_st + n_un, pop["n_app"]
OT = R["OTHER"]
cd = R["churn_days"]
c = E.loc["Chatbot Fired"]
cnt = lambda pct, n: round(pct * n / 100)
t = THM.copy()
t[t.select_dtypes("number").columns] = t.select_dtypes("number").round(1)
ACT = ACT.round(1)
H = []
add = H.append
read = lambda s: add(f'<p style="background:#f4f6f9;padding:6pt;"><b>How to read:</b> {s}</p>')
calc = lambda s: add(f'<p style="background:#f4f6f9;padding:6pt;"><b>How the numbers are calculated:</b> {s}</p>')
add("<html><head><meta charset='utf-8'></head><body style='font-family:Arial;font-size:10.5pt;'>")
add("<h1>July and August 2026 joiners: what stayers who never returned anything do differently from churners</h1>")
add(f"<p><i>Customers who joined in July or August 2026, followed to {END:%d %B %Y}. App activity from MoEngage (data starts 27 June 2026, so "
    "we see these customers' app use from their first day); rentals, returns and payments from our order system. Built 4 Dec 2026.</i></p>")

add("<h2>Key terms used in this doc</h2>")
add(table(pd.DataFrame([
    ("Joiners", f"{n_all:,} customers whose first rental item was delivered in July or August 2026."),
    ("Churners", f"{n_ch:,} joiners who asked to return everything (the return request behind their first full pickup), at any time up to {END:%d %b}."),
    ("Stayers, paying", f"{n_st:,} joiners who have NEVER placed a return request (not even one they cancelled), still have our items and are paying."),
    ("Stayers, stopped paying", f"{n_un:,} joiners who never placed a return request and still have our items, but have not paid for 30+ days."),
    ("Not in the comparison", f"{n_ot:,} joiners who are neither: returned only some items, a return still pending, bought their items, etc."),
    ("Same days after joining", "Each churner is looked at from their joining day to the day before they asked to return everything. Each stayer gets "
                                "the same number of days after joining (a cut-off drawn from the churners' request days), so nobody gets more time."),
    ("Last 30 days / a month earlier", "The last 30 days of that window (for churners: just before asking to return), and the 30 days before that. The "
                                       "'month earlier' view shows whether a difference was there before the decision period."),
], columns=["Term", "What it means"]), [130, 340]))

# ---------------- who is in
add("<h2>Who is in this analysis</h2>")
read("start at the top with everyone who joined in July or August. Each bar keeps only the customers who pass one more rule; the grey line under a "
     "bar says who was left out and why.")
bars = [(f"Joined in July or August 2026:  {n_all:,}", "#08519c", 0, "white"),
        (f"Left out: {n_ot:,} not in the comparison ({OT.get('placed a return request but did not return everything (partial, cancelled or pickup pending)', 0):,} "
         f"returned only some items or have a return pending; {OT.get('other', 0):,} returned items without a full-return record yet; "
         f"{OT.get('never requested, no items now (bought / cancelled)', 0):,} bought their items; {OT.get('full-return request on the joining day', 0):,} "
         "asked to return everything on the joining day)", None, 0, None),
        (f"In the comparison:  {n_cmp:,}", "#4292c6", 40, "white"),
        (f"= {n_st:,} Stayers paying + {n_un:,} Stayers stopped paying + {n_ch:,} Churners", None, 0, None),
        (f"Have app data:  {n_app:,}", "#9ecae1", 80, "#08306b"),
        (f"= {NA['stayer']:,} Stayers paying + {NA['unpaid']:,} stopped paying + {NA['churner']:,} Churners (used in sections 2-5)", None, 0, None)]
for txt, bg, ind, fg in bars:
    if bg:
        add(f'<p style="background:{bg};color:{fg};text-align:center;font-weight:bold;font-size:11pt;margin-left:{ind}pt;margin-right:{ind}pt;">{esc(txt)}</p>')
    else:
        add(f'<p style="text-align:center;font-style:italic;font-size:9pt;color:#555555;">{esc(txt)}</p>')
add(f"<p><b>Important:</b> 'Stayers' means they had not churned by {END:%d %b}. August joiners have been with us only "
    f"{(END - pd.Timestamp('2026-08-31')).days}-{(END - pd.Timestamp('2026-08-01')).days} days, so some of them may still leave.</p>")
add("<h3>Which customers each section uses</h3>")
add(table(pd.DataFrame([
    ("1. Where the joiners are now", f"All {n_all:,}", "Based on rentals and returns, no app data needed"),
    ("2. App activity by month since joining", f"All {n_cmp:,} in the comparison", "Customers without app data are shown as 'No app data'"),
    ("3. Journeys and 5. Activity", f"{n_app:,} with app data", "Their app use is known"),
    ("4. Stayers vs churners (same days)", f"{NA['stayer']:,} / {NA['unpaid']:,} / {NA['churner']:,}", "All with app data"),
    ("4. Last 30 days / a month earlier", f"{N30['stayer']:,} / {N30['unpaid']:,} / {N30['churner']:,} and {N60['stayer']:,} / {N60['unpaid']:,} / {N60['churner']:,}",
     "Need at least 30 (or 60) days in their window"),
], columns=["Doc section", "Customers used (Stayers paying / stopped paying / Churners)", "Why these customers"]), [150, 170, 150]))

# ---------------- in short
LN, M1 = R["LEAVE_NEXT"], R["M1_TO_GROUP"]
rel = lambda name: (t.at[name, "stayer %"], t.at[name, "churner %"])
add("<h2>In short</h2><ul>")
add(f"<li><b>Where they are:</b> of {n_all:,} joiners, <b>{n_st:,} ({100 * n_st / n_all:.0f}%)</b> never asked to return anything and are paying, "
    f"<b>{n_ch:,} ({100 * n_ch / n_all:.0f}%)</b> asked to return everything, and {n_un:,} never asked but stopped paying.</li>")
add(f"<li><b>When churners decide:</b> half asked by day <b>{int(cd.median())}</b> after joining; the biggest wave is at about 3 months, when the "
    f"minimum rental period ends ({100 * cd.between(77, 97).mean():.0f}% asked between day 77 and 97).</li>")
add(f"<li><b>Stayers commit and add, over the same days after joining:</b> placed a new order {rel('Placed a new order')[0]}% vs "
    f"{rel('Placed a new order')[1]}% of churners; changed the tenure when renewing {rel('Changed the tenure when renewing')[0]}% vs "
    f"{rel('Changed the tenure when renewing')[1]}%; accepted autopay {rel('Accepted autopay')[0]}% vs {rel('Accepted autopay')[1]}%; merged plans "
    f"{rel('Merged plans into one (CTD)')[0]}% vs {rel('Merged plans into one (CTD)')[1]}%.</li>")
add(f"<li><b>Churners show it a month before leaving:</b> FAQ page {t.at['Read the FAQ page', 'churner % month earlier']}% vs "
    f"{t.at['Read the FAQ page', 'stayer % month earlier']}% of stayers; buy-out pages {t.at['Looked at buying the items (buy-out)', 'churner % month earlier']}% vs "
    f"{t.at['Looked at buying the items (buy-out)', 'stayer % month earlier']}%; return pages {t.at['Opened the return pages (part of leaving)', 'churner % month earlier']}% vs "
    f"{t.at['Opened the return pages (part of leaving)', 'stayer % month earlier']}%; chatbot {t.at['Used the chatbot', 'churner % month earlier']}% vs "
    f"{t.at['Used the chatbot', 'stayer % month earlier']}%.</li>")
add(f"<li><b>The first month matters:</b> of joiners who looked at returning in month 1, <b>{M1.at['return flow', 'churner']}%</b> churned, vs "
    f"{M1.drop(index=['return flow', 'no app data']).churner.min()}-{M1.drop(index=['return flow', 'no app data']).churner.max()}% of every other month-1 group.</li>")
add(f"<li><b>Churners are more active in the app, not less:</b> typically {ACT.at['churner', 'median_app_days_per_30']} days a month vs "
    f"{ACT.at['stayer', 'median_app_days_per_30']} for stayers, because they come looking for help, refunds, buy-out and return options.</li>")
add("</ul>")

# ---------------- 1
add("<h2>1. Where the July and August joiners are now</h2>")
read("start on the left with all joiners, split by joining month in the middle, and by where they are now on the right. Band width = number of customers.")
add(img("ja_c1.png"))
S = R["STATUS"].rename(index={"Jul": "Joined in July", "Aug": "Joined in August"},
                       columns={"stayer": "Stayers, paying", "unpaid": "Stayers, stopped paying", "churner": "Churners", "other": "Not in the comparison"})
S = S[["Stayers, paying", "Stayers, stopped paying", "Churners", "Not in the comparison"]]
S["Total"] = S.sum(axis=1)
S.loc["Total"] = S.sum()
add(table(S.reset_index().rename(columns={"join_month": "Joining month"}), [110, 80, 80, 70, 80, 50], num_cols=tuple(S.columns)))
add("<h3>When churners asked to return everything</h3>")
read("each bar is one week after joining; its height is how many churners placed the full-return request that week. The dashed line is about 3 months "
     "after joining, when the minimum rental period ends.")
add(img("ja_c2.png", 420))
bands = pd.cut(cd, [0, 29, 59, 76, 97, 400], labels=["Days 1-29", "Days 30-59", "Days 60-76", "Days 77-97 (around 3 months)", "Day 98 or later"])
bt = bands.value_counts().reindex(bands.cat.categories).rename("Churners").to_frame()
bt["Share of churners"] = (100 * bt["Churners"] / len(cd)).round(1).astype(str) + "%"
calc(f"day = days between joining and the day the churner placed the full-return request; share = churners in that band ÷ all {len(cd):,} churners. "
     f"July joiners can be seen up to about day {(END - pd.Timestamp('2026-07-01')).days}, August joiners only up to day "
     f"{(END - pd.Timestamp('2026-08-31')).days}-{(END - pd.Timestamp('2026-08-01')).days}, so late churn is under-counted.")
add(table(bt.reset_index().rename(columns={"decision_day_n": "When", "index": "When"}), [200, 90, 110], num_cols=("Churners", "Share of churners")))

# ---------------- 2
add("<h2>2. What joiners did in the app in each month after joining</h2>")
add("<p>Every joiner is put into <b>one group per month after joining</b> (month 1 = days 0-29, month 2 = days 30-59, month 3 = days 60-89), based on the "
    "most telling thing they did in the app that month (checked in this order):</p>")
add(table(pd.DataFrame([(v, BUCKET_HELP[v] if k != "left" else "had already asked to return everything before the month started")
                        for k, v in BUCKET.items()], columns=["Group", "What the customer did that month"]), [140, 330]))
read("each vertical bar is one month after joining; its blocks are the groups above. Coloured bands show how many customers moved from one group to "
     "another. The dark block grows as churners leave.")
add(img("ja_c3.png"))
calc(f"each joiner in the comparison is in exactly one group per month, so every month adds up to {n_cmp:,}. A churner is in 'Had already left' from "
     "the first month that starts after their request day.")
bc = R["BUCKET_COUNTS"].rename(index=BUCKET)
add(table(bc.reset_index().rename(columns={"index": "Group"}), [170, 90, 90, 90], num_cols=tuple(bc.columns)))
add("<h3>Who churns next</h3>")
read("for each group, the share of its customers who had asked to return everything by the start of the next month.")
add(img("ja_c4.png", 420))
calc(f"% = customers in that group in the month who had asked to return everything by the first day of the next month ÷ all customers in that group "
     f"that month. Example: {LN.at['return flow', LN.columns[1]]}% of joiners who looked at returning in month 2 had asked to return everything by "
     "the start of month 3.")
ln = LN.rename(index=BUCKET)
ln.columns = ["Month 1 group: churned by month 2 (%)", "Month 2 group: churned by month 3 (%)"]
add(table(ln.reset_index().rename(columns={"index": "Group"}), [170, 130, 130], num_cols=tuple(ln.columns)))
add("<h3>Does the first month predict churn?</h3>")
read("each row is what the customer did in the app in month 1; the columns show where that group is now.")
add(img("ja_c5.png", 420))
calc(f"% = customers of that month-1 group who are in that status on {END:%d %b} ÷ all customers in that month-1 group. Example: "
     f"{int(M1.at['return flow', 'customers']):,} joiners looked at returning in month 1; {M1.at['return flow', 'churner']}% of them churned.")
m1 = M1.rename(index=BUCKET, columns={"customers": "Customers", "stayer": "Stayers, paying (%)", "unpaid": "Stayers, stopped paying (%)", "churner": "Churners (%)"})
add(table(m1.reset_index().rename(columns={"Month 1": "Group in month 1", "index": "Group in month 1"}), [150, 70, 90, 90, 80], num_cols=tuple(m1.columns)))

# ---------------- 3
add("<h2>3. How far joiners get in each app journey</h2>")
read("the top bar of each funnel is every joiner (stayers and churners, with app data) who started that journey; each bar below is how many reached that step.")
add(img("ja_c6.png"))
seq = ["Renewal", "Return", "Shopping", "Swap / upgrade", "Buy-out (TTO)", "Autopay switch-off", "Dues"]
ren = F[F["journey"] == "Renewal"]["customers"].tolist()
calc(f"'Customers' = joiners with app data who did that step at least once while they were with us (churners: until the day they asked to return); each "
     f"customer counted once. '% of those who started' = customers at that step ÷ customers at the first step. Example (Renewal): {ren[-1]:,} ÷ {ren[0]:,} "
     f"= {100 * ren[-1] / ren[0]:.0f}%. 'Other touchpoints' % = customers ÷ {n_app:,}.")
fj = F[F["journey"].isin(seq)].copy()
fj["journey"] = fj["journey"].map(lambda j: JOURNEY_NAME.get(j, j))
fj = fj.rename(columns={"journey": "Journey", "step": "Step", "what": "What the customer did", "customers": "Customers", "% of step 1": "% of those who started"})
add(table(fj[["Journey", "Step", "What the customer did", "Customers", "% of those who started"]], [110, 35, 160, 75, 90], num_cols=("Step", "Customers", "% of those who started")))
tp = F[~F["journey"].isin(seq)].rename(columns={"journey": "Area", "what": "What the customer did", "customers": "Customers", "% of app customers": "% of joiners with app data"})
add("<p><b>Other touchpoints</b> (reach only):</p>")
add(table(tp[["Area", "What the customer did", "Customers", "% of joiners with app data"]], [110, 170, 80, 110], num_cols=("Customers", "% of joiners with app data")))

# ---------------- 4
add("<h2>4. What stayers do differently from churners</h2>")
read("ONE chart, both groups on every row: blue = Stayers (paying), dark = Churners. Rows above the dashed line are things stayers did more; rows below "
     "are things churners did more. Both groups are measured over the same days after joining.")
add(img("ja_c7.png"))
calc(f"each % = customers in the group who did the behaviour at least once in their window ÷ all customers in the group with app data (Stayers paying "
     f"{NA['stayer']:,}; Stopped paying {NA['unpaid']:,}; Churners {NA['churner']:,}). Window = joining day up to the day before the churner's request; "
     f"stayers get the same number of days. 'Last 30 days' = the last 30 days of that window ({N30['stayer']:,} / {N30['unpaid']:,} / {N30['churner']:,} "
     f"customers have 30+ days); 'a month earlier' = days 31-60 before the end ({N60['stayer']:,} / {N60['unpaid']:,} / {N60['churner']:,}). A behaviour counts "
     f"if the customer used any of its app screens (Appendix B). Example, 'Used the chatbot': {cnt(t.at['Used the chatbot', 'churner %'], NA['churner']):,} of "
     f"{NA['churner']:,} churners = {t.at['Used the chatbot', 'churner %']:.1f}%; {cnt(t.at['Used the chatbot', 'stayer %'], NA['stayer']):,} of {NA['stayer']:,} "
     f"stayers = {t.at['Used the chatbot', 'stayer %']:.1f}%. 'What it tells us' says whether the gap is real after testing all behaviours at once, and "
     "whether it was already there a month before leaving.")
x = THM.sort_values("gap (stayers - churners, pp)", ascending=False)
x = x[["stayer %", "unpaid %", "churner %", "stayer % last 30", "churner % last 30", "stayer % month earlier", "churner % month earlier", "verdict"]]
x.columns = ["Stayers paying %", "Stopped paying %", "Churners %", "Stayers, last 30 days %", "Churners, last 30 days %", "Stayers, a month earlier %",
             "Churners, a month earlier %", "What it tells us"]
add(table(x.round(1).reset_index().rename(columns={"index": "Behaviour"}), [100, 40, 40, 40, 42, 42, 42, 42, 82], num_cols=tuple(x.columns[:7])))

# ---------------- 5
add("<h2>5. How active each group is, and which of our messages reach them</h2>")
calc("'Did not open the app at all' = customers with no app activity on any day while they were with us ÷ customers in the group with app data. 'Days in "
     "the app per month' = for each customer, days with any app activity ÷ days with us × 30 (churners: until the day they asked to return); 'typical' = "
     "median, 'average' = mean. Example: active on 9 days in 90 days = 9 ÷ 90 × 30 = 3 days per month.")
act = ACT.rename(index={"stayer": "Stayers, paying", "unpaid": "Stayers, stopped paying", "churner": "Churners"}).reset_index()
act.columns = ["Group", "Customers (with app data)", "Did not open the app at all (%)", "Typical days in the app per month", "Average days in the app per month"]
add(table(act, [150, 80, 80, 80, 80], num_cols=tuple(act.columns[1:])))
read("share of each group who received at least one of these messages. These are messages we sent, so they are never counted as customer activity.")
msg = MSG.rename(index=MESSAGE).reset_index()
msg.columns = ["Message we sent", "Stayers, paying (%)", "Stayers, stopped paying (%)", "Churners (%)"]
add(table(msg, [160, 100, 110, 100], num_cols=tuple(msg.columns[1:])))

# ---------------- appendices
add("<h2>Appendix A. Every app screen and action</h2>")
read(f"{len(E)} app events, most used first. Group columns use the same days after joining as section 4.")
calc(f"(example: Chatbot Fired) 'Used by (%)' = joiners with app data who did it at least once while they were with us ÷ {n_app:,} = "
     f"{int(c['used by (customers)']):,} ÷ {n_app:,} = {c['used by %']:.1f}%. 'Stayers paying %' = stayers who did it in their window ÷ {NA['stayer']:,} = "
     f"{cnt(c['stayer %'], NA['stayer']):,} ÷ {NA['stayer']:,} = {c['stayer %']:.1f}%. 'Stopped paying %' = the same for {NA['unpaid']:,}. 'Churners %' = churners "
     f"who did it before their request ÷ {NA['churner']:,} = {cnt(c['churner %'], NA['churner']):,} ÷ {NA['churner']:,} = {c['churner %']:.1f}%. 'Stayers vs "
     f"churners' = Stayers % ÷ Churners % = {c['stayer %']:.2f} ÷ {c['churner %']:.2f} = {c['stayers vs churners (x)']:.2f} (above 1 = more common in stayers, "
     "below 1 = more common in churners). 'Days before request' = for churners, the median number of days between first doing it and asking to return.")
ea = E.copy()
ea["Area"] = ea["family"].map(AREA).fillna(ea["family"])
ea["What it tells us"] = ea["verdict"] + ea["circular"].map({True: " (part of leaving)", False: ""})
ea = ea.reset_index().rename(columns={"index": "App event (MoEngage name)", "used by %": "Used by (%)", "stayer %": "Stayers paying %",
                                      "unpaid %": "Stopped paying %", "churner %": "Churners %", "stayers vs churners (x)": "Stayers vs churners",
                                      "median days before request (churners)": "Days before request"})
ea = ea[["App event (MoEngage name)", "Area", "Used by (%)", "Stayers paying %", "Stopped paying %", "Churners %", "Stayers vs churners",
         "Days before request", "What it tells us"]]
add(table(ea, [110, 60, 38, 42, 42, 40, 42, 40, 76], num_cols=tuple(ea.columns[2:8])))
add("<h2>Appendix B. Which app screens make up each behaviour</h2>")
add(table(THM[["events"]].reset_index().rename(columns={"index": "Behaviour", "events": "App events included (customer did any of them)"}), [150, 320]))
add("<h2>Appendix C. How the numbers were made</h2><ul>")
add("<li><b>Joiners:</b> first rental item (not cancelled) delivered or activated between 1 July and 31 August 2026. Internal test account left out.</li>")
add("<li><b>Churners:</b> the return request behind the customer's first full pickup (same rule as the churn_15d model); requests on the joining day are left out.</li>")
add("<li><b>Stayers:</b> no rental return request of any kind, ever (including cancelled ones), and still holding items on the data date; paying = rent paid up "
    "to at most 30 days before the data date.</li>")
add("<li><b>App activity:</b> MoEngage events, counted once per customer per day, India time; churners' activity stops the day before their request; messages we "
    "sent are kept apart. Differences are only reported if they hold after allowing for testing hundreds of events at once.</li>")
add("<li><b>Limits:</b> August joiners are young (94-124 days), so some stayers may still churn; event details (e.g. which FAQ) are not used.</li></ul>")
add("</body></html>")
open(D + "doc_ja.html", "w").write("\n".join(H))
print("doc_ja.html", round(os.path.getsize(D + "doc_ja.html") / 1e6, 2), "MB")
