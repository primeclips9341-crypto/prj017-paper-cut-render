# Kai tee for PRJ-017: male_casualsuit06 -> teal tee, logos removed, "HowCome" on chest.
# Linux adaptation of the zack-3d-short paint_family.py (kid recipe).
# Run: python3 paint_kai_tee.py
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

SRC = os.path.expanduser("~/.config/blender/4.5/extensions/.user/user_default/mpfb/data/clothes")
OUT = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender/tex")
os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NAME = "male_casualsuit06"

def recolour(img, box, rgb, keep=0.75):
    a = np.asarray(img).astype(np.float32) / 255.0
    x0, y0, x1, y1 = box
    reg = a[y0:y1, x0:x1]
    lum = (0.299 * reg[..., 0] + 0.587 * reg[..., 1] + 0.114 * reg[..., 2])
    shade = lum / max(1e-4, np.percentile(lum, 70))
    shade = 1 - keep + keep * np.clip(shade, 0, 1.3)
    col = np.array(rgb, np.float32)[None, None, :] / 255.0
    new = np.clip(col * shade[..., None], 0, 1)
    reg[:] = new
    a[y0:y1, x0:x1] = reg
    return Image.fromarray((a * 255).astype(np.uint8))

def patch(img, box, src_box):
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    piece = img.crop(src_box).resize((w, h))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([6, 6, w - 6, h - 6], 30, fill=255)
    img.paste(piece, (x0, y0), m.filter(ImageFilter.GaussianBlur(8)))

def uv_mask(name, size=2048):
    vt, faces = [], []
    for line in open(os.path.join(SRC, name, name + ".obj"), encoding="utf8", errors="ignore"):
        if line.startswith("vt "):
            u, v = map(float, line.split()[1:3]); vt.append((u * size, (1 - v) * size))
        elif line.startswith("f "):
            faces.append([int(t.split("/")[1]) - 1 for t in line.split()[1:] if "/" in t and t.split("/")[1]])
    m = Image.new("L", (size, size), 0); d = ImageDraw.Draw(m)
    for f in faces:
        if len(f) >= 3: d.polygon([vt[i] for i in f], fill=255)
    return m.filter(ImageFilter.MaxFilter(5))

kid = Image.open(os.path.join(SRC, NAME, NAME + "_diffuse.png")).convert("RGB")
print("diffuse size:", kid.size)
TEE = (0, 0, 2048, 860)
patch(kid, (380, 250, 640, 330), (120, 520, 380, 600))    # small chest logo (front)
patch(kid, (840, 220, 1580, 440), (900, 520, 1640, 740))  # big back logo
mask = np.asarray(uv_mask(NAME).crop(TEE)) > 128
teal = recolour(kid.crop(TEE), (0, 0, TEE[2], TEE[3]), (13, 140, 140), keep=0.75)
base = kid.crop(TEE); base.paste(teal, (0, 0), Image.fromarray((mask * 255).astype(np.uint8)))
kid.paste(base, (0, 0))

# "HowCome" in white, centred on the chest (same spot as the kid's "MR UDO")
tx, ty, tw = 360, 345, 340
txt = Image.new("RGBA", (tw, tw // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
size = 10
while True:
    f = ImageFont.truetype(FONT, size + 4)
    if d.textlength("HowCome", font=f) > tw * 0.94: break
    size += 4
f = ImageFont.truetype(FONT, size)
bb = d.textbbox((0, 0), "HowCome", font=f)
d.text(((tw - (bb[2] - bb[0])) / 2 - bb[0], (tw // 2 - (bb[3] - bb[1])) / 2 - bb[1]), "HowCome", font=f, fill=(250, 246, 238, 255))
kid.paste(txt, (tx - tw // 2, ty - tw // 4), txt)
out_path = os.path.join(OUT, "kai_tee_diffuse.png")
kid.save(out_path)
print("SAVED", out_path)
