import sys, re, numpy as np, cv2, vtracer
from PIL import Image
src, out = sys.argv[1:3]
im = Image.open(src).convert("RGB").resize((2048, 2048), Image.LANCZOS)
a = cv2.medianBlur(np.array(im), 5).astype(np.int32)
pal = np.array([[255,255,255],[22,22,22],[180,180,180],[112,111,107],[220,188,86],[52,118,174]])
d = ((a[:, :, None, :] - pal[None, None]) ** 2).sum(-1)
q = pal[d.argmin(-1)].astype(np.uint8)
Image.fromarray(q).save(out + "_q.png")
vtracer.Config(hierarchical="cutout",
    mode="spline", filter_speckle=10, color_precision=8, layer_difference=8, corner_threshold=60,
    length_threshold=4.0, splice_threshold=45, path_precision=3).convert_file(out + "_q.png", out + "_raw.svg")
s = open(out + "_raw.svg").read()
paths = re.findall(r"<path[^>]*/>", s)
def col(p):
    m = re.search(r'fill="#([0-9A-Fa-f]{6})"', p); return tuple(int(m.group(1)[i:i+2], 16) for i in (0, 2, 4))
keep = [p for p in paths if min(col(p)) < 235]
head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048" width="2048" height="2048">'
open(out + ".svg", "w").write(head + "".join(keep) + "</svg>")
dark = [re.sub(r'fill="#([0-9A-Fa-f]{6})"', lambda m: 'fill="#F3ECE0"' if max(col(p)) < 60 else m.group(0), p) for p in keep]
open(out + "_oscuro.svg", "w").write(head + "".join(dark) + "</svg>")
print(len(paths), "->", len(keep))
