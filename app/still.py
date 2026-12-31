import base64
import io
import json
import secrets
from pathlib import Path
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent


def decode(value):
    data = base64.b64decode(value.split(",", 1)[-1], validate=True)
    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as im:
        if im.width * im.height > 16000000 or getattr(im, "is_animated", False):
            raise ValueError("Use still images up to 16 megapixels")
        return ImageOps.exif_transpose(im).convert("RGB")


def prepare(data, folder):
    prompt = data.get("prompt", "").strip()
    if not prompt or len(prompt) > 3000 or "<picture" in prompt.lower():
        raise ValueError("Provide a prompt without Picture tags, up to 3000 characters")
    if set(data) - {"prompt", "source", "reference", "mask", "seed", "width", "height"}:
        raise ValueError("Unsupported input key")
    images = {key: decode(data[key]) for key in ("source","reference","mask") if key in data}
    source, mask = images.get("source"), images.get("mask")
    if not source and images:
        raise ValueError("A reference or mask requires a source")
    if mask and mask.size != source.size:
        raise ValueError("Mask dimensions must match source")
    graph = json.loads((HERE/"still.api.json").read_text())
    node = graph["4"]["inputs"]
    width, height = data.get("width", 1024), data.get("height", 1024)
    if source:
        if "width" in data or "height" in data:
            raise ValueError("Edits derive dimensions from the source")
        scale = min(1536/max(source.size), 1024/(source.width*source.height)**0.5)
        width, height = [round(x*scale/32)*32 for x in source.size]
        prompt = "Edit <Picture 1>. Keep its identity, framing, pose and all unrelated details. " + prompt
        if "reference" in images:
            prompt += " Use <Picture 2> only as the visual reference for the requested change. Keep the composition of <Picture 1>."
        for i, key in enumerate(("source","reference")):
            if key in images:
                name = folder.name + "/" + key + ".png"
                images[key].save(folder/(key+".png"))
                graph[str(12+i)] = {"class_type":"LoadImage","inputs":{"image":name}}
                node["ref_images.ref_image_"+str(i)] = [str(12+i),0]
    if not all(type(x) is int and 256 <= x <= 1536 and x%32 == 0 for x in (width,height)) or width*height > 1200000:
        raise ValueError("Use 256–1536 per side in multiples of 32, at most 1.2 MP. Crop extreme aspect ratios.")
    seed = data.get("seed", secrets.randbits(53))
    if type(seed) is not int or not 0 <= seed < 2**53:
        raise ValueError("Seed must be an unsigned 53-bit integer")
    graph["7"]["inputs"]["noise_seed"] = seed
    node.update(prompt=prompt,width=width,height=height)
    graph["11"]["inputs"]["filename_prefix"] = folder.name+"/still"
    return graph, source, mask


def finish(result, source, mask):
    if mask:
        result = Image.composite(result.convert("RGB").resize(source.size, Image.Resampling.LANCZOS),
                                 source, mask.convert("L"))
    buf = io.BytesIO()
    result.save(buf, format="PNG")
    if buf.tell() > 6500000:
        raise ValueError("Result too large. Resize the source before submitting.")
    return base64.b64encode(buf.getvalue()).decode()
