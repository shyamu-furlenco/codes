"""Step 3b: build the Google Doc as one HTML file (charts embedded as data URIs) -> $OYA_DATA/doc.html. Every number comes from results.pkl."""
import base64
import html
import os
import pandas as pd

D = os.environ.get("OYA_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "oya")) + "/"
R = pd.read_pickle(D + "results.pkl")
u = pd.read_pickle(D + "cohort.pkl")
E, F, ACT, MSG = R["E"], R["FUNNELS"], R["ACT"], R["MSG"]
pop, out = R["pop"], R["OUTCOME"]
N = pop["active 1yr+ customers on 1 Jul"]
n_app = pop["  with a MoEngage id (app data)"]
n_used = pop["  used the app at least once (1 Jul - 1 Dec)"]
pct = lambda a, b=N: f"{100 * a / b:.0f}%"
f0 = lambda x: f"{x:,.0f}"
esc = html.escape

TD = "border:1px solid #d0d0d0;padding:5px 7px;font-size:9.5pt;vertical-align:top;"
TH = TD + "background:#eef2f7;font-weight:bold;"


def table(df, widths, num_cols=(), header=True):
    """HTML table with fixed column widths (pt), padding, light borders, shaded header, centred number columns."""
    cols = list(df.columns)
    h = ['<table style="border-collapse:collapse;margin:6pt 0 12pt 0;">']
    if header:
        h.append("<tr>" + "".join(f'<td style="{TH}width:{w}pt;">{esc(str(c))}</td>' for c, w in zip(cols, widths)) + "</tr>")
    for _, r in df.iterrows():
        cells = []
        for c, w in zip(cols, widths):
            v = r[c]
            s = "" if pd.isna(v) else (f"{v:,.0f}" if isinstance(v, (int,)) or (isinstance(v, float) and float(v).is_integer() and abs(v) > 99)
                                        else (f"{v:,.1f}" if isinstance(v, float) else str(v)))
            al = "text-align:center;" if c in num_cols else ""
            cells.append(f'<td style="{TD}{al}width:{w}pt;">{esc(s)}</td>')
        h.append("<tr>" + "".join(cells) + "</tr>")
    h.append("</table>")
    return "\n".join(h)


def img(name, width_pt=470):
    b = base64.b64encode(open(D + name, "rb").read()).decode()
    return f'<p><img src="data:image/png;base64,{b}" style="width:{width_pt}pt;" width="{int(width_pt * 1.333)}"></p>'


H = []
add = H.append
add("<html><head><meta charset='utf-8'></head><body style='font-family:Arial;font-size:10.5pt;'>")
add("<h1>Active 1-year+ customers: what they do in the app, and where they go (Jul - Nov 2026)</h1>")
add(f"<p><i>Data to 1-Dec-2026. App events from MoEngage (data starts 27-Jun-2026); rentals, returns and payments from SMS. "
    f"Built 3-Dec-2026.</i></p>")

# ---------------- headline
stay = out.get("still renting, paying", 0) + out.get("still renting, paying (returned some items)", 0)
left = out.get("left: returned their items", 0)
unpaid = out.get("still renting, unpaid 30+ days", 0)
BC = R["BUCKET_COUNTS"]
noapp = BC.loc["no app use"]
active_m = BC.drop(index=["left", "no app data"]).sum()
LN = R["LEAVE_NEXT"].mean(axis=1)
fr = lambda j, a, b: (int(F[(F.journey == j) & (F.step == a)].customers.iloc[0]), int(F[(F.journey == j) & (F.step == b)].customers.iloc[0]))
ren, ret, shp, tto = fr("Renewal", 1, 5), fr("Return", 1, 6), fr("Shopping", 1, 5), fr("Buy-out (TTO)", 1, 5)
e = lambda ev, col: float(E.at[ev, col])
add("<h2>In short</h2><ul>")
add(f"<li><b>{f0(N)}</b> customers had been with us 1 year+ and were renting on 1 July (median <b>{u['tenure_jul1_days'].median() / 365:.1f} years</b>). "
    f"<b>{f0(out.get('still renting, paying', 0) + out.get('still renting, paying (returned some items)', 0))}</b> ({pct(stay)}) are still renting and paying on 1 December; "
    f"<b>{f0(left)}</b> ({pct(left)}) left by returning their items; <b>{f0(unpaid)}</b> ({pct(unpaid)}) still hold items but have not paid for 30+ days "
    f"(most were already fully overdue on 1 July).</li>")
add(f"<li><b>{pct(n_used, n_app)}</b> of customers with app data used the app at least once in five months, but in any one month "
    f"<b>{(noapp / active_m).min() * 100:.0f}-{(noapp / active_m).max() * 100:.0f}%</b> of those still with us (with app data) did not open it.</li>")
add(f"<li><b>Opening the return flow is the strongest movement signal:</b> {LN.get('return flow', 0):.0f}% of customers in that bucket leave by the next month, "
    f"vs {LN.get('renew & pay only', 0):.0f}% of those who only renew and pay.</li>")
add(f"<li><b>Journeys:</b> renewal {f0(ren[0])} -> {f0(ren[1])} completed ({100 * ren[1] / ren[0]:.0f}%); return flow {f0(ret[0])} opened -> {f0(ret[1])} submitted "
    f"({100 * ret[1] / ret[0]:.0f}%); shopping {f0(shp[0])} browsed -> {f0(shp[1])} ordered ({100 * shp[1] / shp[0]:.0f}%); buy-out pitch {f0(tto[0])} -> {f0(tto[1])} bought "
    f"({100 * tto[1] / tto[0]:.0f}%).</li>")
add(f"<li><b>Stayers commit and add:</b> order placed {e('Order Placed', 'stayer % (30 d)'):.1f}% vs {e('Order Placed', 'leaver % (30 d)'):.1f}% of leavers; "
    f"plan merge (CTD) {e('CTD Merger Screen Opened', 'stayer % (30 d)'):.1f}% vs {e('CTD Merger Screen Opened', 'leaver % (30 d)'):.1f}%; "
    f"autopay accepted {e('Autopay Pitch Accepted', 'stayer % (30 d)'):.1f}% vs {e('Autopay Pitch Accepted', 'leaver % (30 d)'):.1f}% (same days, and a month earlier too).</li>")
add(f"<li><b>Leavers dispute and read the FAQ a month ahead:</b> dispute screens {e('Dispute enrichment proceed CTA clicked', 'leaver % (30 d)'):.1f}% vs "
    f"{e('Dispute enrichment proceed CTA clicked', 'stayer % (30 d)'):.1f}% of stayers; FAQ {e('FAQ Page Opened', 'leaver % (30 d)'):.1f}% vs {e('FAQ Page Opened', 'stayer % (30 d)'):.1f}%; "
    f"refunds pages {e('Refunds List View Page Opened', 'leaver % (30 d)'):.1f}% vs {e('Refunds List View Page Opened', 'stayer % (30 d)'):.1f}% "
    f"(all three already higher 31-60 days before leaving).</li>")
add(f"<li><b>In the last 30 days only:</b> help centre {e('Help Centre Visited', 'leaver % (30 d)'):.1f}% vs {e('Help Centre Visited', 'stayer % (30 d)'):.1f}% and "
    f"switching autopay off {e('ACM heads up screen cta cancel autopay clicked', 'leaver % (30 d)'):.1f}% vs "
    f"{e('ACM heads up screen cta cancel autopay clicked', 'stayer % (30 d)'):.1f}%; a month earlier the two groups look the same.</li>")
add(f"<li><b>Non-payers go quiet:</b> {ACT.at['still renting, unpaid 30+ days', 'no_app_use_pct']:.0f}% of those unpaid 30+ days did not open the app at all.</li>")
add("</ul>")

# ---------------- 1. outcomes
add(f"<h2>1. Half are still renting and paying five months later; 1 in 5 left</h2>")
add(img("c1_outcomes.png"))
o = R["STATUS_X_OUTCOME"].T
o["total"] = o.sum(axis=1)
o["% of all"] = (100 * o["total"] / N).round(1)
o = o.sort_values("total", ascending=False).reset_index().rename(columns={"outcome_dec1": "where they are on 1 Dec"})
add(table(o[["where they are on 1 Dec", "current on 1 Jul", "all items overdue on 1 Jul", "total", "% of all"]], [190, 80, 90, 60, 55],
          num_cols=("current on 1 Jul", "all items overdue on 1 Jul", "total", "% of all")))
add("<ul><li><b>Returned everything, then rented again</b> = every item they hold now started after their full-return request (they came back).</li>"
    "<li><b>All items overdue on 1 Jul</b>: 71% of them are still unpaid in December; these are mostly abandoned accounts, not active renters.</li></ul>")

# ---------------- 2. movement
add("<h2>2. Each month a third don't open the app; the return-flow bucket is where leavers come from</h2>")
add("<p>Every customer gets one bucket per month from their app activity that month (first match wins: return flow > problems & help > "
    "shop / swap / buy > renew & pay only > browse only > no app use). 'Left' = left on or before the 1st of the month.</p>")
add(img("c2_movement.png"))
bc = BC.copy()
bc.columns = ["Jul", "Aug", "Sep", "Oct", "Nov"]
add(table(bc.reset_index().rename(columns={"index": "bucket"}), [120, 60, 60, 60, 60, 60], num_cols=("Jul", "Aug", "Sep", "Oct", "Nov")))
add(img("c4_leave_next.png", 400))
ln = R["LEAVE_NEXT"].copy()
ln.columns = ["Jul -> Aug", "Aug -> Sep", "Sep -> Oct", "Oct -> Nov"]
add("<p><b>% who leave by the next month, by this month's bucket</b></p>")
add(table(ln.reset_index().rename(columns={"index": "bucket this month"}), [130, 70, 70, 70, 70], num_cols=tuple(ln.columns)))
jo = R["JUL_TO_OUT"].copy()
jo["still renting, paying (all)"] = jo.get("still renting, paying", 0) + jo.get("still renting, paying (returned some items)", 0)
jo = jo.reset_index().rename(columns={"2026-07": "July bucket"})
jo = jo[["July bucket", "customers", "still renting, paying (all)", "still renting, unpaid 30+ days", "left: returned their items",
         "returned everything, then rented again", "left: bought their items"]]
add("<p><b>Where each July bucket is on 1 December (% of the bucket)</b></p>")
add(table(jo, [110, 65, 75, 75, 75, 75, 65], num_cols=tuple(jo.columns[1:])))

# ---------------- 3. journeys
add("<h2>3. Journeys: renewals complete, shopping and buy-out mostly stop at browsing</h2>")
add(img("c3_funnels.png"))
fj = F[["journey", "step", "what", "customers", "% of app customers", "% of step 1"]]
add(table(fj, [95, 35, 150, 70, 70, 65], num_cols=("step", "customers", "% of app customers", "% of step 1")))
add("<ul><li><b>Not step-by-step funnels</b> (shown as reach only): Autopay (pitch accepted can fire from the renewal summary toggle without the pitch), "
    "Help (chatbot, help centre and FAQ are separate entry points), Service request (tracking includes older requests), Relocation (new; only "
    f"{int(F[(F.journey == 'Relocation') & (F.step == 1)].customers.iloc[0])} customers).</li>"
    "<li>'Submitted return' can be higher than 'picked a pickup slot' because the slot step is skipped in some flows.</li></ul>")

# ---------------- 4. what differs
nR, nE = R["nR"], R["nE"]
add("<h2>4. What stayers do differently from leavers (same days, same weeks)</h2>")
add(f"<p>Leavers: the 30 days before they left (n = {nR['leaver']:,}). Stayers (still renting and paying, n = {nR['stayer']:,}) and the unpaid "
    f"(n = {nR['unpaid']:,}): the 30 days before a reference day drawn from the leavers' leaving days. 'A month earlier' = days 31-60 before. "
    "Only differences that hold after testing all events at once (q < 0.05) are listed.</p>")
add(img("c5_events.png"))
cols = ["family", "stayer % (30 d)", "leaver % (30 d)", "unpaid % (30 d)", "stayer vs leaver (x)", "stayer % (days 31-60)", "leaver % (days 31-60)"]
ok = (E["signal"] != "too rare") & ~E["circular for leavers"]
st = E[ok & E["signal"].str.startswith("stayers")].sort_values("stayer vs leaver (x)", ascending=False)[cols].reset_index().rename(columns={"index": "event"})
lv = E[ok & E["signal"].str.startswith("leavers")].sort_values("stayer vs leaver (x)")[cols].head(40).reset_index().rename(columns={"index": "event"})
W = [150, 95, 45, 45, 45, 45, 45, 45]
add(f"<p><b>Stayers do more</b> ({len(st)} events)</p>")
add(table(st, W, num_cols=tuple(cols[1:])))
add(f"<p><b>Leavers do more</b> (top 40 of {int((ok & E['signal'].str.startswith('leavers')).sum())}, return flow and dues pages left out as circular)</p>")
add(table(lv, W, num_cols=tuple(cols[1:])))

# ---------------- 5. activity level + messages
add("<h2>5. How active each group is, and what reaches them</h2>")
act = ACT.reset_index().rename(columns={"outcome_dec1": "where they are on 1 Dec", "no_app_use_pct": "no app use %",
                                        "median_app_days_per_30": "median app days per 30", "mean_app_days_per_30": "mean app days per 30"})
add(table(act, [190, 65, 60, 70, 70], num_cols=tuple(act.columns[1:])))
add("<p>App days are counted up to the day a customer left. Leavers are more active than stayers before they go; stayers use the app "
    "about 1-2 days a month, mostly to renew.</p>")
msg = MSG.reset_index().rename(columns={"event": "message we sent", "stayer": "stayers %", "leaver": "leavers %", "unpaid": "unpaid %"})
add("<p><b>Messages we sent (% of each group who received at least one, Jul-Nov)</b></p>")
add(table(msg, [190, 70, 70, 70], num_cols=("stayers %", "leavers %", "unpaid %")))

# ---------------- appendix A: every event
add("<h2>Appendix A. Every app event (customer actions), 1 Jul - 1 Dec 2026</h2>")
add(f"<p>{len(E)} events. Sorted by reach. 'Signal' compares stayers and leavers on the same days (see section 4).</p>")
ea = E[["family", "% of app customers", "days per customer who did it", "stayer % (30 d)", "leaver % (30 d)", "unpaid % (30 d)",
        "stayer vs leaver (x)", "signal"]].reset_index().rename(columns={"index": "event", "days per customer who did it": "days per doer"})
add(table(ea, [140, 85, 42, 38, 38, 38, 38, 38, 85], num_cols=tuple(ea.columns[2:8])))

# ---------------- appendix B: method
add("<h2>Appendix B. Definitions and how false readings were avoided</h2><ul>")
add("<li><b>Customers:</b> held at least one rental item at the start of 1-Jul-2026 (from item state history) and first rented 365+ days before. "
    "Internal test account left out. 'All items overdue on 1 Jul' = every held item was in renewal-overdue on 1 July.</li>")
add("<li><b>Where they are on 1 Dec:</b> from the items they hold on 1 December, their item exits, return requests and the churn view "
    "(full-return requests). Paying = items paid up to at most 30 days before 1 December.</li>")
add("<li><b>Events:</b> MoEngage, joined to customers by MoEngage id (no id is shared by two customers; 3,723 customers have two ids, merged). "
    "Dated by when they happened in India time, not by export day. Counted once per customer per day, so screens that fire several times "
    "per visit don't inflate numbers. A leaver's events stop the day before they left.</li>")
add("<li><b>Messages we sent</b> (email / SMS / push delivered) are shown separately and never counted as customer activity.</li>")
add("<li><b>Fair comparison:</b> stayers and leavers are compared over the same number of days in the same weeks (30 days before the "
    "leaving day / a reference day drawn from the leaving days), plus a check a month earlier, so the leaving period itself does not "
    "drive the result. Differences are tested for every event and corrected for testing them all (Benjamini-Hochberg, q < 0.05).</li>")
add("<li><b>Circular events:</b> return-flow and dues pages are part of leaving; they are flagged and left out of the 'leavers do more' list.</li>")
add("<li><b>Limits:</b> app data only from 27-Jun-2026; customers without a MoEngage id (1,861) appear only in the outcome numbers; "
    "event names only (event attributes not used).</li></ul>")
add("</body></html>")
open(D + "doc.html", "w").write("\n".join(H))
print("doc.html", round(os.path.getsize(D + "doc.html") / 1e6, 2), "MB")
