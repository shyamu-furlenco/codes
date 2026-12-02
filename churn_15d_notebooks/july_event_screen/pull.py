"""Local pulls for testing the notebook's pandas logic (read-only SELECTs through the user's SQL connector; token from Keychain,
never printed). usage: python pull.py name ...   reads sql/<name>.sql, writes $JES_DATA/<name>.pkl"""
import os, subprocess, sys, time
import pandas as pd
from databricks import sql

OUT = os.environ.get("JES_DATA", os.path.join(os.environ.get("TMPDIR", "/tmp"), "jes"))
HERE = os.path.dirname(os.path.abspath(__file__))
tok = subprocess.run(["security", "find-generic-password", "-s", "databricks-mcp", "-a", "shyamu.yadav@furlenco.com", "-w"],
                     capture_output=True, text=True).stdout.strip()
for name in sys.argv[1:]:
    q = open(os.path.join(HERE, "sql", f"{name}.sql")).read()
    assert q.lstrip().upper().startswith(("SELECT", "WITH")), "read-only only"
    t0 = time.time()
    with sql.connect(server_hostname="dbc-c35c1c4c-58ed.cloud.databricks.com", http_path="/sql/1.0/warehouses/19afafffa353216f",
                     access_token=tok) as con, con.cursor() as cur:
        cur.execute(q)
        cols = [d[0] for d in cur.description]
        df = pd.DataFrame([tuple(r) for r in cur.fetchall()], columns=cols)
    df.to_pickle(os.path.join(OUT, f"{name}.pkl"))
    print(f"{name}: {len(df):,} rows, {time.time() - t0:.0f}s")
