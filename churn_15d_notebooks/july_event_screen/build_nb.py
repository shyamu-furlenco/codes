"""Assemble nb/ cells into a Databricks SOURCE notebook (july_event_screen.py). Run from this folder."""
import ast

md = lambda f: ("md", open(f).read().strip())
code = lambda f: ("code", open(f).read().rstrip())
N = "nb/"
cells = [md(N + "m01.md"), code(N + "c02.py"),
         ("md", "## 2. Groups and matched windows"), code(N + "c03.py"), code(N + "c04.py"),
         ("md", "## 3. Events and the screen\nEvery event, churners vs stayers. The full table is saved as CSV and shown for download; "
                "the printed lists below are the top churner-leaning (not circular), early churner-leaning, stayer-leaning, and messages."),
         code(N + "c05.py"), code(N + "c06.py"), code(N + "c07.py"), code(N + "c08.py"),
         ("md", "## 4. Charts"), code(N + "c09.py")]
for kind, src in cells:
    if kind == "code":
        ast.parse(src)
parts = ["\n".join(["# MAGIC %md"] + [("# MAGIC " + l).rstrip() for l in src.splitlines()]) if kind == "md" else src for kind, src in cells]
open("july_event_screen.py", "w").write("# Databricks notebook source\n" + "\n\n# COMMAND ----------\n\n".join(parts) + "\n")
print(len(cells), "cells written")
