"""Read-only SQL via the statement API with token from env DATABRICKS_TOKEN, else macOS Keychain (never printed). usage: qk.py query.sql out.csv"""
import json, os, subprocess, sys, time, urllib.request
import pandas as pd
HOST, WH = "https://dbc-c35c1c4c-58ed.cloud.databricks.com", "19afafffa353216f"
tok = os.environ.get("DATABRICKS_TOKEN") or subprocess.run(["security", "find-generic-password", "-s", "databricks-mcp", "-a", os.environ.get("KEYCHAIN_ACCOUNT", ""), "-w"], capture_output=True, text=True).stdout.strip()
def call(method, path, body=None):
    req = urllib.request.Request(HOST + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))
sql = open(sys.argv[1]).read(); assert sql.lstrip().upper().startswith(("SELECT", "WITH")), "read-only only"
r = call("POST", "/api/2.0/sql/statements", {"warehouse_id": WH, "statement": sql, "wait_timeout": "50s", "disposition": "EXTERNAL_LINKS", "format": "JSON_ARRAY"})
sid = r["statement_id"]
while r["status"]["state"] in ("PENDING", "RUNNING"):
    time.sleep(5); r = call("GET", f"/api/2.0/sql/statements/{sid}")
if r["status"]["state"] != "SUCCEEDED": raise SystemExit(json.dumps(r["status"]))
cols = [c["name"] for c in r["manifest"]["schema"]["columns"]]; rows = []; res = r.get("result", {})
while True:
    for link in res.get("external_links", []):
        rows += json.load(urllib.request.urlopen(link["external_link"]))
        nxt = link.get("next_chunk_internal_link")
        if nxt: res = call("GET", nxt); break
    else: break
pd.DataFrame(rows, columns=cols).to_csv(sys.argv[2], index=False); print(len(rows), "rows ->", sys.argv[2])
