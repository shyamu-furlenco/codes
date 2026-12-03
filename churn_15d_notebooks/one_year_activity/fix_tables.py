"""Build Docs API requests that set column widths and restyle the header row of every table, from a .docx export.
Positions come from the same index model as table_index.py. No text is inserted or deleted, so all indexes stay valid.
usage: fix_tables.py <export.docx> <out.json>"""
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

exec(open(__file__.replace("fix_tables.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
WIDTHS = [[120, 350], [170, 80, 80, 70, 60], [140, 330], [150, 62, 62, 62, 62, 62], [150, 80, 80, 80, 80], [110, 60, 70, 75, 70, 60, 60],
          [110, 35, 160, 75, 90], [110, 170, 80, 110], [130, 50, 50, 55, 50, 50, 95], [130, 50, 50, 55, 50, 50, 95],
          [160, 75, 80, 80, 80], [170, 90, 90, 100], [125, 70, 40, 40, 40, 45, 45, 75], [150, 320]]
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
i, tabs = 1, []
for el in root.find(W + "body"):
    if el.tag == W + "tbl":
        rows = el.findall(W + "tr")
        r0 = rows[0]
        r0_len = 1 + sum(1 + sum(block_len(x) for x in tc if x.tag in (W + "p", W + "tbl")) for tc in r0.findall(W + "tc"))
        tabs.append((i, len(r0.findall(W + "tc")), r0_len))
    i += block_len(el)
assert len(tabs) == len(WIDTHS), (len(tabs), len(WIDTHS))
req = []
pad = lambda v: {"magnitude": v, "unit": "PT"}
for (s, ncol, r0_len), widths in zip(tabs, WIDTHS):
    assert ncol == len(widths), (s, ncol, widths)
    loc = {"index": s}
    for c, w in enumerate(widths):
        req.append({"updateTableColumnProperties": {"tableStartLocation": loc, "columnIndices": [c],
                                                    "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pad(w)},
                                                    "fields": "width,widthType"}})
    req.append({"updateTableCellStyle": {"tableRange": {"tableCellLocation": {"tableStartLocation": loc, "rowIndex": 0, "columnIndex": 0},
                                                        "rowSpan": 1, "columnSpan": ncol},
                                         "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.933, "green": 0.949, "blue": 0.969}}},
                                                            "paddingLeft": pad(7), "paddingRight": pad(7), "paddingTop": pad(5), "paddingBottom": pad(5)},
                                         "fields": "backgroundColor,paddingLeft,paddingRight,paddingTop,paddingBottom"}})
    req.append({"updateTextStyle": {"range": {"startIndex": s + 1, "endIndex": s + 1 + r0_len},
                                    "textStyle": {"bold": True, "fontSize": pad(9.5)}, "fields": "bold,fontSize"}})
json.dump(req, open(sys.argv[2], "w"), separators=(",", ":"))
print(len(tabs), "tables,", len(req), "requests ->", sys.argv[2])
