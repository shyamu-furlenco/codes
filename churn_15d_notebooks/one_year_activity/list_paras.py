"""List paragraphs starting with a prefix, with their Docs start/end index, from a .docx export. usage: list_paras.py <docx> <prefix>"""
import sys
import zipfile
import xml.etree.ElementTree as ET

exec(open(__file__.replace("list_paras.py", "table_index.py")).read().split("i = 1")[0])   # W, para_len, block_len
root = ET.fromstring(zipfile.ZipFile(sys.argv[1]).read("word/document.xml"))
i = 1
for el in root.find(W + "body"):
    n = block_len(el)
    if el.tag == W + "p":
        txt = "".join(t.text or "" for t in el.iter(W + "t"))
        if txt.startswith(sys.argv[2]):
            print(i, i + n, txt[:90])
    i += n
