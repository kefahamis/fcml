"""Cut individual products out of the white-background spec photos as transparent PNGs."""
import cv2, numpy as np, os
src, out = "public/img", "public/img/cans"
jobs = [("cyl", "product_cylcans.jpg", (135, 48, 215, 240)),
        ("san", "product_sancans.jpg", (100, 62, 320, 190)),
        ("ropp", "product_ropp.jpg", (115, 10, 170, 110)),
        ("bucket", "product_plastindustl.jpg", (145, 10, 135, 145))]
made = []
for name, f, (x, y, w, h) in jobs:
    im = cv2.imread(os.path.join(src, f))[y:y + h, x:x + w]
    im = cv2.copyMakeBorder(im, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    im = cv2.fastNlMeansDenoisingColored(im, None, 5, 5, 5, 15)
    im = cv2.resize(im, None, fx=4, fy=4, interpolation=cv2.INTER_LANCZOS4)
    im = cv2.bilateralFilter(im, 7, 28, 7)
    blur = cv2.GaussianBlur(im, (0, 0), 2.2); im = cv2.addWeighted(im, 1.55, blur, -0.55, 0)
    # background = near-white pixels connected to the border (keeps white labels inside a can)
    near = (im.min(axis=2) > 232).astype(np.uint8)
    hh, ww = near.shape; mask = np.zeros((hh + 2, ww + 2), np.uint8); bg = near.copy()
    for px, py in [(0, 0), (ww - 1, 0), (0, hh - 1), (ww - 1, hh - 1), (ww // 2, 0), (ww // 2, hh - 1)]:
        if bg[py, px] == 1: cv2.floodFill(bg, mask, (px, py), 2)
    fg = (bg != 2).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    parts = sorted([i for i in range(1, n) if stats[i, 4] > 9000], key=lambda i: -stats[i, 4])
    for k, i in enumerate(parts[:4]):
        m = (lab == i).astype(np.uint8) * 255
        m = cv2.erode(m, np.ones((3, 3), np.uint8)); a = cv2.GaussianBlur(m, (0, 0), 1.6)
        X, Y, W, H = stats[i, 0], stats[i, 1], stats[i, 2], stats[i, 3]
        rgba = np.dstack([im, a])[Y:Y + H, X:X + W]
        fn = f"{name}-{k + 1}.png"; cv2.imwrite(os.path.join(out, fn), rgba); made.append((fn, W, H))
print(made)
# contact sheet on a blue ground
tiles = []
for fn, W, H in made:
    p = cv2.imread(os.path.join(out, fn), cv2.IMREAD_UNCHANGED); s = 300 / max(p.shape[:2])
    p = cv2.resize(p, None, fx=s, fy=s); t = np.full((320, 320, 3), (212, 85, 47), np.uint8)
    oy, ox = (320 - p.shape[0]) // 2, (320 - p.shape[1]) // 2; al = p[:, :, 3:4] / 255.0
    t[oy:oy + p.shape[0], ox:ox + p.shape[1]] = (p[:, :, :3] * al + t[oy:oy + p.shape[0], ox:ox + p.shape[1]] * (1 - al)).astype(np.uint8)
    tiles.append(t)
while len(tiles) % 5: tiles.append(np.full((320, 320, 3), (212, 85, 47), np.uint8))
cv2.imwrite(os.environ["SHEET"], np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]))
