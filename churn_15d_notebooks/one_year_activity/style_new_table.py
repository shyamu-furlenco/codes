"""Batch 3 for the 'Which customers each section uses' table: normal text, bold shaded header, widths, padding, pinned header.
usage: style_new_table.py <rows.json> <table start index>"""
import json
import sys

rows = json.load(open(sys.argv[1]))
s = int(sys.argv[2])
u16 = lambda x: len(x.encode("utf-16-le")) // 2
row_len = [1 + sum(1 + u16(c) + 1 for c in r) for r in rows]
total = 2 + sum(row_len)
hdr_end = s + 1 + row_len[0]
pt = lambda v: {"magnitude": v, "unit": "PT"}
loc = {"index": s}
req = [
    {"updateParagraphStyle": {"range": {"startIndex": s, "endIndex": s + total}, "paragraphStyle": {"namedStyleType": "NORMAL_TEXT"},
                              "fields": "namedStyleType"}},
    {"updateTextStyle": {"range": {"startIndex": s, "endIndex": s + total},
                         "textStyle": {"bold": False, "italic": False, "fontSize": pt(9.5), "weightedFontFamily": {"fontFamily": "Arial", "weight": 400},
                                       "foregroundColor": {"color": {"rgbColor": {"red": 0, "green": 0, "blue": 0}}}},
                         "fields": "bold,italic,fontSize,weightedFontFamily,foregroundColor"}},
    {"updateTextStyle": {"range": {"startIndex": s + 1, "endIndex": hdr_end}, "textStyle": {"bold": True}, "fields": "bold"}},
]
for c, w in enumerate([150, 140, 180]):
    req.append({"updateTableColumnProperties": {"tableStartLocation": loc, "columnIndices": [c],
                                                "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pt(w)}, "fields": "width,widthType"}})
req.append({"updateTableCellStyle": {"tableRange": {"tableCellLocation": {"tableStartLocation": loc, "rowIndex": 0, "columnIndex": 0},
                                                    "rowSpan": len(rows), "columnSpan": 3},
                                     "tableCellStyle": {"paddingLeft": pt(7), "paddingRight": pt(7), "paddingTop": pt(5), "paddingBottom": pt(5)},
                                     "fields": "paddingLeft,paddingRight,paddingTop,paddingBottom"}})
req.append({"updateTableCellStyle": {"tableRange": {"tableCellLocation": {"tableStartLocation": loc, "rowIndex": 0, "columnIndex": 0},
                                                    "rowSpan": 1, "columnSpan": 3},
                                     "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.933, "green": 0.949, "blue": 0.969}}}},
                                     "fields": "backgroundColor"}})
req.append({"pinTableHeaderRows": {"tableStartLocation": loc, "pinnedHeaderRowsCount": 1}})
print("table", s, "to", s + total, "header to", hdr_end, file=sys.stderr)
print(json.dumps(req))
