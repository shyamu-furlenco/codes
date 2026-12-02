"""Local pulls for the long-stayer notebook test (read-only SELECTs through the user's SQL connector; token from Keychain, never printed).
usage: python pull.py name   -> data/name.parquet, from sql/name.sql"""
import subprocess, sys, time, pandas as pd
from databricks import sql
tok = subprocess.run(["security","find-generic-password","-s","databricks-mcp","-a","shyamu.yadav@furlenco.com","-w"],capture_output=True,text=True).stdout.strip()
for name in sys.argv[1:]:
    q = open(f"sql/{name}.sql").read()
    assert q.lstrip().upper().startswith(("SELECT", "WITH")), "read-only only"
    t0 = time.time()
    with sql.connect(server_hostname="dbc-c35c1c4c-58ed.cloud.databricks.com", http_path="/sql/1.0/warehouses/19afafffa353216f", access_token=tok) as con, con.cursor() as cur:
        cur.execute(q); cols = [d[0] for d in cur.description]; rows = cur.fetchall()
    df = pd.DataFrame([tuple(r) for r in rows], columns=cols)
    df.to_pickle(f"data/{name}.pkl")
    print(f"{name}: {len(df):,} rows, {time.time()-t0:.0f}s")
