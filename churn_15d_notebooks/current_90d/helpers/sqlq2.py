"""Read-only query through the user's databricks-sql-connector (token from env DATABRICKS_TOKEN, else macOS Keychain service databricks-mcp; never printed). usage: sqlq.py file.sql out.csv"""
import os, subprocess, sys, pandas as pd
from databricks import sql
tok = os.environ.get("DATABRICKS_TOKEN") or subprocess.run(["security", "find-generic-password", "-s", "databricks-mcp", "-a", os.environ.get("KEYCHAIN_ACCOUNT", ""), "-w"],
                     capture_output=True, text=True).stdout.strip()
q = open(sys.argv[1]).read()
assert q.lstrip().upper().startswith(("SELECT", "WITH", "SHOW", "DESCRIBE")), "read-only queries only"
with sql.connect(server_hostname="dbc-c35c1c4c-58ed.cloud.databricks.com", http_path="/sql/1.0/warehouses/19afafffa353216f",
                 access_token=tok) as con, con.cursor() as cur:
    cur.execute(q); rows = cur.fetchall(); cols = [d[0] for d in cur.description]
pd.DataFrame([tuple(r) for r in rows], columns=cols).to_csv(sys.argv[2], index=False)
print(f"{len(rows):,} rows -> {sys.argv[2]}")
