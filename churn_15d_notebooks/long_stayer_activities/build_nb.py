"""Assemble nb/ cells into cells.json and a Databricks SOURCE notebook (long_stayer_activities.py). Run from this folder."""
import ast, json
md = lambda f: {"type": "markdown", "source": open(f).read().strip()}
code = lambda *fs: {"type": "code", "source": "\n".join(open(f).read().rstrip() for f in fs)}
N = "nb/"
cells = [md(N + "m01.md"), code(N + "c02.py"), md(N + "m03.md"), code(N + "c03.py", N + "c03b.py"), md(N + "m05.md"), code(N + "c04.py"),
         code(N + "c05.py"), code(N + "c05b.py"), md(N + "m06.md"), code(N + "c06.py"), md(N + "m07.md"), code(N + "c07.py"), code(N + "c08.py"),
         md(N + "m09.md"), code(N + "c09.py")]
for c in cells:
    if c["type"] == "code":
        ast.parse(c["source"])
json.dump(cells, open("cells.json", "w"), indent=0)
parts = ["\n".join(["# MAGIC %md"] + [("# MAGIC " + l).rstrip() for l in c["source"].splitlines()]) if c["type"] == "markdown"
         else c["source"] for c in cells]
open("long_stayer_activities.py", "w").write("# Databricks notebook source\n" + "\n\n# COMMAND ----------\n\n".join(parts) + "\n")
print(len(cells), "cells written")
