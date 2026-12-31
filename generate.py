"""Submit a RunPod still-image job and save the resulting PNG."""
import argparse
import base64
import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

p = argparse.ArgumentParser()
p.add_argument("prompt")
for field in ("source","reference","mask"):
    p.add_argument("--"+field,type=Path)
p.add_argument("--seed", type=int)
p.add_argument("--out", type=Path, default=Path("result.png"))
p.add_argument("--dry-run", action="store_true")
args = p.parse_args()
if (args.reference or args.mask) and not args.source:
    p.error("Provide --source for edits")
data = {"prompt":args.prompt}
if args.seed is not None:
    data["seed"] = args.seed
for key in ("source","reference","mask"):
    path = getattr(args,key)
    if path:
        data[key] = base64.b64encode(path.read_bytes()).decode()
body = json.dumps({"input":data}).encode()
if len(body) > 9500000:
    p.error("Resize or compress the inputs to fit the request budget")
if args.dry_run:
    print("Input fields", list(data), "Request bytes",len(body))
    raise SystemExit
if args.out.exists():
    p.error("Choose an unused output filename")
endpoint = os.environ.get("RUNPOD_ENDPOINT_ID","")
token = os.environ.get("RUNPOD_API_KEY")
if not re.fullmatch("[A-Za-z0-9_-]+",endpoint) or not token:
    p.error("Set RUNPOD_ENDPOINT_ID and RUNPOD_API_KEY")

def call(path, payload=None):
    url = "https://api.runpod.ai/v2/"+endpoint+"/"+path
    headers = {"Authorization":"Bearer "+token,"Content-Type":"application/json"}
    with urlopen(Request(url,data=payload,headers=headers),timeout=90) as r:
        return json.load(r)

job = call("run",body)
job_id = job["id"]
print("Job",job_id,flush=True)
deadline = time.monotonic()+1800
while job["status"] in ("IN_QUEUE","IN_PROGRESS","RUNNING"):
    if time.monotonic()>deadline:
        raise SystemExit("Polling stopped. Check the existing job before retrying.")
    time.sleep(5)
    job = call("status/"+job_id)
out = job.get("output") or {}
if job["status"] != "COMPLETED" or "image" not in out:
    raise SystemExit(str(job.get("error") or out.get("error") or job["status"]))
with args.out.open("xb") as dest:
    dest.write(base64.b64decode(out["image"],validate=True))
print(args.out,"seed",out["seed"])
