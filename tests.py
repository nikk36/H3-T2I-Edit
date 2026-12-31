import base64, io, tempfile
from pathlib import Path
from PIL import Image
from still import prepare, finish, decode

def image(color):
    b = io.BytesIO()
    Image.new("RGB",(512,512),color).save(b,"PNG")
    return base64.b64encode(b.getvalue()).decode()

with tempfile.TemporaryDirectory() as tmp:
    for count in range(3):
        data = dict(prompt="Change the background",seed=42)
        if count:
            data["source"] = image("red")
        if count == 2:
            data["reference"] = image("blue")
        g, source, mask = prepare(data, Path(tmp))
        inputs = g["4"]["inputs"]
        assert sum(k.startswith("ref_images.") for k in inputs) == count
        for i in range(count):
            assert inputs["ref_images.ref_image_"+str(i)] == [str(12+i),0]
            assert "<Picture "+str(i+1)+">" in inputs["prompt"]
        for node in g.values():
            for v in node["inputs"].values():
                if isinstance(v,list):
                    assert v[0] in g
    mask = Image.new("L",source.size,0)
    mask.putpixel((0,0),255)
    result = decode(finish(decode(image("blue")),source,mask))
    assert result.getpixel((0,0)) == (0,0,255)
    assert result.getpixel((1,0)) == (255,0,0)
print("Three modes and mask composition passed")
