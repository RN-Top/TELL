# hudparts.py
# Shapes for the overlay: panels, rings,
# bars, brackets, timeline.

import math

import cv2
import numpy as np

AA = cv2.LINE_AA

# colors are BGR
CYAN = (255, 222, 64)
CYAN_DIM = (120, 96, 22)
MESH = (74, 60, 14)
AMBER = (36, 150, 255)
WHITE = (245, 245, 245)
GREY = (150, 150, 150)
TRACK = (70, 62, 40)


def P(v):
    return int(round(v))


def round_rect_fill(mask, x, y, w, h, r):
    x, y, w, h, r = map(P, (x, y, w, h, r))
    cv2.rectangle(mask, (x + r, y),
                  (x + w - r, y + h), 255, -1)
    cv2.rectangle(mask, (x, y + r),
                  (x + w, y + h - r), 255, -1)
    for cx, cy in ((x + r, y + r),
                   (x + w - r, y + r),
                   (x + r, y + h - r),
                   (x + w - r, y + h - r)):
        cv2.circle(mask, (cx, cy), r, 255,
                   -1, AA)


def round_rect_line(img, x, y, w, h, r,
                    color, th=1):
    x, y, w, h, r = map(P, (x, y, w, h, r))
    cv2.line(img, (x + r, y), (x + w - r, y),
             color, th, AA)
    cv2.line(img, (x + r, y + h),
             (x + w - r, y + h), color, th, AA)
    cv2.line(img, (x, y + r), (x, y + h - r),
             color, th, AA)
    cv2.line(img, (x + w, y + r),
             (x + w, y + h - r), color, th, AA)
    arcs = (((x + r, y + r), 180),
            ((x + w - r, y + r), 270),
            ((x + w - r, y + h - r), 0),
            ((x + r, y + h - r), 90))
    for c, a in arcs:
        cv2.ellipse(img, c, (r, r), a, 0, 90,
                    color, th, AA)


def ring_ticks(img, cx, cy, r, color):
    for i in range(60):
        a = math.radians(i * 6 - 90)
        long = i % 5 == 0
        r0 = r - (10 if long else 5)
        p0 = (P(cx + r0 * math.cos(a)),
              P(cy + r0 * math.sin(a)))
        p1 = (P(cx + r * math.cos(a)),
              P(cy + r * math.sin(a)))
        cv2.line(img, p0, p1, color, 1, AA)


def ring(img, cx, cy, r, frac, color, th):
    c = (P(cx), P(cy))
    cv2.circle(img, c, P(r), TRACK, th, AA)
    frac = max(0.0, min(1.0, frac))
    if frac > 0:
        cv2.ellipse(img, c, (P(r), P(r)), -90,
                    0, 360 * frac, color, th,
                    AA)


def spinner(img, cx, cy, r, t, color, th):
    start = (t * 240) % 360
    c = (P(cx), P(cy))
    cv2.circle(img, c, P(r), TRACK, th, AA)
    cv2.ellipse(img, c, (P(r), P(r)), start,
                0, 70, color, th, AA)
    cv2.ellipse(img, c, (P(r), P(r)),
                start + 180, 0, 40, color,
                th, AA)


def bar(img, x, y, w, h, frac, color):
    x, y, w, h = map(P, (x, y, w, h))
    cv2.rectangle(img, (x, y), (x + w, y + h),
                  TRACK, -1)
    f = max(0.0, min(1.0, frac))
    if f > 0:
        cv2.rectangle(img, (x, y),
                      (x + P(w * f), y + h),
                      color, -1)


def brackets(img, x0, y0, x1, y1, n,
             color, th=2):
    x0, y0, x1, y1, n = map(
        P, (x0, y0, x1, y1, n))
    for (x, y, dx, dy) in (
            (x0, y0, 1, 1), (x1, y0, -1, 1),
            (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv2.line(img, (x, y), (x + dx * n, y),
                 color, th, AA)
        cv2.line(img, (x, y), (x, y + dy * n),
                 color, th, AA)


def timeline(img, x, y, w, h, vals, calib,
             color):
    # vals: list of 0-100 or None,
    # calib: fraction of clip used as
    # baseline (shaded)
    x, y, w, h = map(P, (x, y, w, h))
    cv2.rectangle(img, (x, y),
                  (x + P(w * calib), y + h),
                  (60, 48, 20), -1)
    for i in range(1, 4):
        yy = y + P(h * i / 4)
        cv2.line(img, (x, yy), (x + w, yy),
                 (55, 50, 35), 1, AA)
    n = len(vals)
    if n < 2:
        return
    pts = []
    for i, v in enumerate(vals):
        if v is None:
            continue
        px = x + w * i / (n - 1)
        py = y + h - h * v / 100.0
        pts.append([P(px), P(py)])
    if len(pts) > 1:
        arr = np.array(pts, np.int32)
        cv2.polylines(img, [arr], False,
                      color, 1, AA)


def playhead(img, x, y, h, color):
    x, y, h = P(x), P(y), P(h)
    cv2.line(img, (x, y - 4), (x, y + h + 4),
             color, 1, AA)
    cv2.circle(img, (x, y - 4), 3, color,
               -1, AA)
