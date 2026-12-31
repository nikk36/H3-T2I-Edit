import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image
import runpod
from still import prepare, finish

ROOT = Path("/comfyui")
BASE = "http://127.0.0.1:8188"
INPUT = ROOT/"input"
INPUT.mkdir(exist_ok=True)
process = None


def api(path, body=None):
    req = Request(BASE+path, data=json.dumps(body).encode() if body else None,
                  headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def stop():
    if process and process.poll() is None:
        process.kill()
        process.wait()


def ready():
    global process
    if process and process.poll() is None:
        return
    process = subprocess.Popen([sys.executable,"main.py","--listen","127.0.0.1",
                                "--disable-auto-launch","--disable-metadata"], cwd=ROOT)
    for _ in range(180):
        if process.poll() is not None:
            raise RuntimeError("ComfyUI exited during startup")
        try:
            api("/system_stats")
            break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("ComfyUI startup timed out")
    for name in ("MM1FrameMiniMaxH3ReferenceToImage","MM1FrameMiniMaxH3StillDecode"):
        if name not in api("/object_info/"+name):
            raise RuntimeError("Missing node "+name)


def handler(job):
    with tempfile.TemporaryDirectory(dir=INPUT, prefix="edit_") as tmp:
        folder = Path(tmp)
        out = ROOT/"output"/folder.name
        try:
            graph, source, mask = prepare(job["input"], folder)
        except (ValueError, TypeError, OSError, AttributeError):
            return {"error":"Invalid prompt, image, mask or dimensions. Check the README."}
        try:
            ready()
            pid = api("/prompt", {"prompt":graph})["prompt_id"]
            deadline = time.monotonic()+1200
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("ComfyUI stopped")
                record = api("/history/"+pid).get(pid)
                if record:
                    if "11" not in record["outputs"]:
                        raise RuntimeError("Generation failed, inspect ComfyUI logs")
                    name = record["outputs"]["11"]["images"][0]["filename"]
                    with Image.open(out/Path(name).name) as im:
                        png = finish(im, source, mask)
                    api("/history", {"delete":[pid]})
                    return {"image":png,"format":"png","seed":graph["7"]["inputs"]["noise_seed"]}
                time.sleep(1)
            raise RuntimeError("Inference timed out")
        except Exception as exc:
            stop()
            return {"error":str(exc) if isinstance(exc, (RuntimeError,ValueError)) else
                    "ComfyUI request failed. Check volume, nodes and worker logs."}
        finally:
            shutil.rmtree(out,ignore_errors=True)


if __name__ == "__main__":
    runpod.serverless.start({"handler":handler})
