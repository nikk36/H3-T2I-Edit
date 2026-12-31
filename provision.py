"""Run once on the Pod with the intended network volume mounted."""
import argparse, json
from pathlib import Path
from huggingface_hub import hf_hub_download

p = argparse.ArgumentParser()
p.add_argument("--root",type=Path,default=Path("/workspace"))
args = p.parse_args()
if not args.root.is_dir():
    p.error("Mount the volume first")
for folder,name in json.loads(Path(__file__).with_name("models.json").read_text()).items():
    result = hf_hub_download(repo_id="Comfy-Org/MiniMax-H3",
                             filename=folder+"/"+name, local_dir=args.root/"models")
    print(result)
