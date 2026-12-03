import sys, json, os
YT = __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, YT)
import build_spec
from PIL import Image
S = os.environ.get("PV_OUT", "/tmp")
name = sys.argv[1]
spec = build_spec.load(f"{YT}/specs/{name}.json"); G = build_spec.setup(spec)
ims = []
for i, s in enumerate(spec["slides"], 1):
    if not s.get("body"): continue
    png, h = G.render(s["_body"], s.get("title", ""), s.get("sub", ""), f"pv{i:02d}")
    im = Image.open(png).convert("RGB"); print(i, "scale", getattr(G, "LAST_SCALE", None), "h", h, im.size, s.get("title", "")[:20])
    ims.append(im.resize((640, 360)))
cols = 3; rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 640, rows * 360), "white")
for k, im in enumerate(ims): sheet.paste(im, ((k % cols) * 640, (k // cols) * 360))
sheet.save(f"{S}/pv_{name}.png")
