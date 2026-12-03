"""Requests that set keepWithNext + keepLinesTogether on every heading paragraph, from a .docx export (positions as in table_index.py).
usage: heading_keep.py <export.docx>  -> prints the JSON request list"""
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

exec(open(__file__.replace("heading_keep.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
i, req, names = 1, [], []
for el in root.find(W + "body"):
    n = block_len(el)
    if el.tag == W + "p":
        st = el.find(f"{W}pPr/{W}pStyle")
        if st is not None and st.get(W + "val", "").lower().startswith(("heading", "title")):
            req.append({"updateParagraphStyle": {"range": {"startIndex": i, "endIndex": i + n - 1},
                                                 "paragraphStyle": {"keepWithNext": True, "keepLinesTogether": True},
                                                 "fields": "keepWithNext,keepLinesTogether"}})
            names.append("".join(t.text or "" for t in el.iter(W + "t"))[:50])
    i += n
print(json.dumps(req, separators=(",", ":")))
print(len(req), "headings:", names, file=sys.stderr)
