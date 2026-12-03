"""Keep the funnel together: keepWithNext on the funnel note lines, page break before the 'Who is in this analysis' heading.
usage: keep_funnel.py <export.docx> -> JSON requests"""
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

exec(open(__file__.replace("keep_funnel.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
i, req, hits = 1, [], []
for el in root.find(W + "body"):
    n = block_len(el)
    if el.tag == W + "p":
        txt = "".join(t.text or "" for t in el.iter(W + "t"))
        rng = {"startIndex": i, "endIndex": i + n}
        if txt.startswith(("Left out:", "= everyone in this doc")):
            req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"keepWithNext": True}, "fields": "keepWithNext"}})
            hits.append(txt[:30])
        if txt == "Who is in this analysis":
            req.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": {"pageBreakBefore": True}, "fields": "pageBreakBefore"}})
            hits.append(txt)
    i += n
print(json.dumps(req))
print(hits, file=sys.stderr)
