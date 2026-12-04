"""Compute Google Docs start indexes of every top-level table from a .docx export of the doc (read_doc is too large for the connector).
Index model (Docs API): body starts at 1; paragraph = UTF-16 text + 1 per inline object + 1 newline;
table = 1 (start) + rows (1 + cells (1 + cell paragraphs)) + 1 (end)."""
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
body = root.find(W + "body")


def u16(s):
    return len(s.encode("utf-16-le")) // 2


def para_len(p):
    n = 0
    for el in p.iter():
        if el.tag == W + "t":
            n += u16(el.text or "")
        elif el.tag in (W + "tab", W + "br", W + "cr"):
            n += 1
        elif el.tag == W + "drawing":
            n += 1
    return n + 1


def block_len(el):
    if el.tag == W + "p":
        return para_len(el)
    if el.tag == W + "tbl":
        n = 2
        for tr in el.findall(W + "tr"):
            n += 1
            for tc in tr.findall(W + "tc"):
                n += 1 + sum(block_len(x) for x in tc if x.tag in (W + "p", W + "tbl"))
        return n
    return 0


i = 1
tables = []
for el in body:
    if el.tag == W + "tbl":
        rows = el.findall(W + "tr")
        first = "".join(t.text or "" for t in rows[0].iter(W + "t"))[:60]
        tables.append((i, len(rows), first))
    i += block_len(el)
print("body end index ~", i)
for s, r, f in tables:
    print(f"table start {s:>7}  rows {r:>4}  header: {f}")
