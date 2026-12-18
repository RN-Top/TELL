# hudtext.py
# Clean text for the video overlay.
# Uses DejaVu fonts that ship with
# matplotlib (already installed).

import functools
import os

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(
    matplotlib.get_data_path(), "fonts", "ttf")
SANS = "DejaVuSans.ttf"
BOLD = "DejaVuSans-Bold.ttf"
MONO = "DejaVuSansMono.ttf"
MONOB = "DejaVuSansMono-Bold.ttf"


@functools.lru_cache(maxsize=64)
def font(name, size):
    path = os.path.join(FONTS, name)
    return ImageFont.truetype(path, size)


@functools.lru_cache(maxsize=4096)
def mask(text, name, size, gap):
    # white-on-black mask of the text
    f = font(name, size)
    asc, desc = f.getmetrics()
    h = asc + desc
    widths = [f.getlength(c) for c in text]
    w = int(sum(widths) + gap * len(text)) + 2
    img = Image.new("L", (max(w, 1), h), 0)
    d = ImageDraw.Draw(img)
    x = 0.0
    for c, cw in zip(text, widths):
        d.text((x, 0), c, font=f, fill=255)
        x += cw + gap
    return np.asarray(img)


def put(img, text, x, y, size=14,
        name=SANS, color=(255, 255, 255),
        anchor="lt", gap=0, alpha=1.0):
    # draws text; anchor like "lt", "mm",
    # "rb" (left/mid/right, top/mid/bottom)
    m = mask(text, name, int(size), gap)
    h, w = m.shape
    x, y = int(x), int(y)
    if anchor[0] == "m":
        x -= w // 2
    elif anchor[0] == "r":
        x -= w
    if anchor[1] == "m":
        y -= h // 2
    elif anchor[1] == "b":
        y -= h
    H, W = img.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return w
    a = m[y0 - y:y1 - y, x0 - x:x1 - x]
    a = a.astype(np.float32)[..., None]
    a *= alpha / 255.0
    roi = img[y0:y1, x0:x1].astype(np.float32)
    col = np.array(color, np.float32)
    roi = roi * (1 - a) + col * a
    img[y0:y1, x0:x1] = roi.astype(np.uint8)
    return w


def width(text, size=14, name=SANS, gap=0):
    return mask(text, name, int(size),
                gap).shape[1]
