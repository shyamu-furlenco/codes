"""Import / export a SOURCE notebook. Token from Keychain, never printed.
usage: ws_import.py import <file> <workspace path> [<expected current file>]
         without the 3rd argument import never overwrites; with it, the notebook is replaced only if its current workspace
         content equals <expected current file> (so edits made in Databricks since the last import are never lost)
       ws_import.py export <workspace path> <file>"""
import base64, json, subprocess, sys, urllib.error, urllib.parse, urllib.request
tok = subprocess.run(["security", "find-generic-password", "-s", "databricks-mcp", "-a", "shyamu.yadav@furlenco.com", "-w"],
                     capture_output=True, text=True).stdout.strip()
host, H = "https://dbc-c35c1c4c-58ed.cloud.databricks.com", {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
norm = lambda b: "\n".join(l.rstrip() for l in b.decode().splitlines()).strip()


def current(path):
    r = urllib.request.Request(host + "/api/2.0/workspace/export?" + urllib.parse.urlencode({"path": path, "format": "SOURCE"}), headers=H)
    for _ in range(3):
        try:
            return base64.b64decode(json.loads(urllib.request.urlopen(r).read().decode())["content"])
        except Exception as e:      # the proxy sometimes cuts a large response short; retry
            err = e
    raise err


if sys.argv[1] == "file":          # upload a plain workspace file (e.g. a CSV); never overwrites
    src, path = sys.argv[2], sys.argv[3]
    assert path.startswith("/Users/shyamu.yadav@furlenco.com/"), "write path restricted"
    body = {"path": path, "format": "AUTO", "overwrite": False, "content": base64.b64encode(open(src, "rb").read()).decode()}
    req = urllib.request.Request(host + "/api/2.0/workspace/import", data=json.dumps(body).encode(), headers=H)
    try:
        urllib.request.urlopen(req).read()
        print("uploaded", path)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:300])
    sys.exit()
if sys.argv[1] == "import":
    src, path = sys.argv[2], sys.argv[3]
    assert path.startswith("/Users/shyamu.yadav@furlenco.com/"), "write path restricted"
    overwrite = len(sys.argv) > 4
    if overwrite:
        assert norm(current(path)) == norm(open(sys.argv[4], "rb").read()), "workspace notebook changed since the last import: not replaced"
    body = {"path": path, "format": "SOURCE", "language": "PYTHON", "overwrite": overwrite,
            "content": base64.b64encode(open(src, "rb").read()).decode()}
    req = urllib.request.Request(host + "/api/2.0/workspace/import", data=json.dumps(body).encode(), headers=H)
else:
    path, dst = sys.argv[2], sys.argv[3]
    req = urllib.request.Request(host + "/api/2.0/workspace/export?" + urllib.parse.urlencode({"path": path, "format": "SOURCE"}), headers=H)
try:
    out = json.loads(urllib.request.urlopen(req).read().decode() or "{}")
    if sys.argv[1] == "export":
        open(dst, "wb").write(base64.b64decode(out["content"]))
        print("exported ->", dst)
    else:
        print("imported", path)
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode()[:300])
