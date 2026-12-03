"""Batch 1 requests: insert the 'Who is in this analysis' section (heading, how-to-read, funnel bars, left-out notes, split line,
table title) before the 'In short' heading of the clear-version doc. Funnel = shaded paragraphs with growing side indents.
usage: add_selection_section.py <insert index of 'In short' paragraph start> <revisionId> -> prints JSON {requests, writeControl, table_at}"""
import json
import sys

AT, REV = int(sys.argv[1]), sys.argv[2]
u16 = lambda s: len(s.encode("utf-16-le")) // 2
rgb = lambda h: {"color": {"rgbColor": {"red": int(h[1:3], 16) / 255, "green": int(h[3:5], 16) / 255, "blue": int(h[5:7], 16) / 255}}}
pt = lambda v: {"magnitude": v, "unit": "PT"}

lines = [  # (text, kind, extra)
    ("Who is in this analysis", "h2", None),
    ("How to read: start at the top with everyone who has ever rented from us. Each bar below keeps only the customers who pass one more "
     "rule; the grey line under a bar says who was left out at that step and why.", "read", None),
    ("Everyone who has ever rented from us:  469,355", "bar", (0, "#08519c", True)),
    ("Left out: 219,501 who started renting after 1 Jul 2025 (less than a year with us)", "note", None),
    ("Started renting on or before 1 Jul 2025 (1+ year with us):  247,414", "bar", (1, "#2171b5", True)),
    ("Left out: 177,408 who had already returned, bought or cancelled all their items before 1 Jul 2026", "note", None),
    ("Still had at least one of our items on 1 Jul 2026:  70,006", "bar", (2, "#4292c6", True)),
    ("= everyone in this doc. Left out of the app sections only: 1,861 with no app data", "note", None),
    ("Have app data (used in sections 3, 4 and 5):  68,145", "bar", (3, "#9ecae1", False)),
    ("Where the 70,006 are on 1 Dec 2026: 40,665 Stayers (still renting and paying), 15,037 Leavers (returned their items), "
     "11,381 Stopped paying, 2,923 other (came back after leaving, bought the items, or pickup pending).", "body", None),
    ("Not included at all: UNLMTD and outright-purchase customers (rental customers only), and an internal test account.", "body", None),
    ("Which customers each section uses", "h3", None),
]
text = "".join(t + "\n" for t, _, _ in lines)
req = [{"insertText": {"location": {"index": AT}, "text": text}}]
pos, spans = AT, []
for t, kind, extra in lines:
    spans.append((pos, pos + u16(t), kind, extra, t))
    pos += u16(t) + 1
end = pos
# reset everything inserted to plain body text first
req.append({"updateParagraphStyle": {"range": {"startIndex": AT, "endIndex": end}, "paragraphStyle": {"namedStyleType": "NORMAL_TEXT"},
                                     "fields": "namedStyleType"}})
req.append({"updateTextStyle": {"range": {"startIndex": AT, "endIndex": end - 1},
                                "textStyle": {"bold": False, "italic": False, "fontSize": pt(10.5),
                                              "weightedFontFamily": {"fontFamily": "Arial", "weight": 400}},
                                "fields": "bold,italic,fontSize,weightedFontFamily"}})
for s, e, kind, extra, t in spans:
    rng = {"startIndex": s, "endIndex": e + 1}
    if kind in ("h2", "h3"):
        req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"namedStyleType": "HEADING_2" if kind == "h2" else "HEADING_3",
                                                                              "keepWithNext": True, "keepLinesTogether": True},
                                             "fields": "namedStyleType,keepWithNext,keepLinesTogether"}})
        req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": e}, "textStyle": {"bold": True,
                                        "fontSize": pt(16 if kind == "h2" else 13)}, "fields": "bold,fontSize"}})
    elif kind == "read":
        req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"shading": {"backgroundColor": rgb("#f4f6f9")},
                                                                              "spaceAbove": pt(4), "spaceBelow": pt(10)},
                                             "fields": "shading,spaceAbove,spaceBelow"}})
        req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": s + u16("How to read:")}, "textStyle": {"bold": True},
                                        "fields": "bold"}})
    elif kind == "bar":
        level, colour, white = extra
        ind = 45 * level
        req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"shading": {"backgroundColor": rgb(colour)}, "alignment": "CENTER",
                                                                              "indentStart": pt(ind), "indentEnd": pt(ind), "spaceAbove": pt(2),
                                                                              "spaceBelow": pt(2), "lineSpacing": 160, "keepWithNext": True},
                                             "fields": "shading,alignment,indentStart,indentEnd,spaceAbove,spaceBelow,lineSpacing,keepWithNext"}})
        req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": e},
                                        "textStyle": {"bold": True, "fontSize": pt(11),
                                                      "foregroundColor": rgb("#ffffff" if white else "#08306b")},
                                        "fields": "bold,fontSize,foregroundColor"}})
    elif kind == "note":
        req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"alignment": "CENTER", "spaceAbove": pt(1), "spaceBelow": pt(3),
                                                                              "keepWithNext": True},
                                             "fields": "alignment,spaceAbove,spaceBelow,keepWithNext"}})
        req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": e},
                                        "textStyle": {"italic": True, "fontSize": pt(9), "foregroundColor": rgb("#555555")},
                                        "fields": "italic,fontSize,foregroundColor"}})
    elif kind == "body":
        req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"spaceAbove": pt(8), "spaceBelow": pt(4)},
                                             "fields": "spaceAbove,spaceBelow"}})
        b = t.split(":")[0] + ":"
        req.append({"updateTextStyle": {"range": {"startIndex": s, "endIndex": s + u16(b)}, "textStyle": {"bold": True}, "fields": "bold"}})
# the table goes after the last line (table title): its endIndex - 1
table_at = spans[-1][1]
print(json.dumps({"requests": req, "writeControl": {"requiredRevisionId": REV}, "table_at": table_at, "inserted_units": end - AT},
                 separators=(",", ":")))
