"""Post-upload fixes for the never-returned doc, from its .docx export (positions as in table_index.py):
funnel bars as shaded, narrowing paragraphs; keep headings / how-to-read boxes with the next block; pin every table's header row.
usage: fix_nr_doc.py <export.docx> -> prints the JSON request list"""
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

exec(open(__file__.replace("fix_nr_doc.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
BARS = [("Everyone who has ever rented", "#08519c", True), ("Started renting on or before", "#2171b5", True),
        ("Still had at least one item", "#4292c6", True), ("Never placed a return request:", "#6baed6", True),
        ("Still have our items on 1 Dec:", "#9ecae1", False), ("Have app data:", "#c6dbef", False)]
STEP = 28
rgb = lambda h: {"color": {"rgbColor": {"red": int(h[1:3], 16) / 255, "green": int(h[3:5], 16) / 255, "blue": int(h[5:7], 16) / 255}}}
pt = lambda v: {"magnitude": v, "unit": "PT"}
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
i, req, found = 1, [], []
for el in root.find(W + "body"):
    n = block_len(el)
    if el.tag == W + "tbl":
        req.append({"pinTableHeaderRows": {"tableStartLocation": {"index": i}, "pinnedHeaderRowsCount": 1}})
    elif el.tag == W + "p":
        txt = "".join(t.text or "" for t in el.iter(W + "t"))
        st = el.find(f"{W}pPr/{W}pStyle")
        style = st.get(W + "val", "").lower() if st is not None else ""
        rng = {"startIndex": i, "endIndex": i + n}
        if style.startswith(("heading", "title")) or txt.startswith("How to read:"):
            req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"keepWithNext": True, "keepLinesTogether": True},
                                                 "fields": "keepWithNext,keepLinesTogether"}})
        for lvl, (prefix, colour, white) in enumerate(BARS):
            if txt.startswith(prefix):
                ind = pt(STEP * lvl)
                req.append({"updateTextStyle": {"range": {"startIndex": i, "endIndex": i + n - 1}, "textStyle": {}, "fields": "backgroundColor"}})
                req.append({"updateTextStyle": {"range": {"startIndex": i, "endIndex": i + n - 1},
                                                "textStyle": {"bold": True, "fontSize": pt(10.5), "foregroundColor": rgb("#ffffff" if white else "#08306b")},
                                                "fields": "bold,fontSize,foregroundColor"}})
                req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {
                    "shading": {"backgroundColor": rgb(colour)}, "alignment": "CENTER", "indentStart": ind, "indentEnd": ind, "indentFirstLine": ind,
                    "spaceAbove": pt(2), "spaceBelow": pt(2), "lineSpacing": 160, "keepWithNext": True},
                    "fields": "shading,alignment,indentStart,indentEnd,indentFirstLine,spaceAbove,spaceBelow,lineSpacing,keepWithNext"}})
                found.append(txt)
    i += n
assert len(found) == len(BARS), found
print(json.dumps(req, separators=(",", ":")))
print(len(req), "requests; bars:", found, file=sys.stderr)
