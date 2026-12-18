# facefind.py
# Finds faces (even small ones) with
# OpenCV's YuNet detector, then follows
# the chosen face with a zoomed-in crop
# so MediaPipe sees it up close.
# Finds faces only; never identifies who.

import os

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
YUNET = os.path.join(
    HERE, "models",
    "face_detection_yunet_2023mar.onnx")
CROP = 480       # crop size fed to MediaPipe
ZOOM = 2.4       # crop = face size x this
SMOOTH = 0.5

_det = {}


def detector(w, h):
    d = _det.get("d")
    if d is None:
        d = cv2.FaceDetectorYN.create(
            YUNET, "", (w, h), 0.6, 0.3, 50)
        _det["d"] = d
    d.setInputSize((w, h))
    return d


def find_faces(bgr):
    h, w = bgr.shape[:2]
    n, f = detector(w, h).detect(bgr)
    if f is None:
        return []
    boxes = [tuple(float(v) for v in r[:4])
             for r in f]
    return sorted(boxes, key=lambda b: b[0])


def draw_boxes(bgr, boxes):
    img = bgr.copy()
    for i, (x, y, w, h) in enumerate(boxes):
        p0 = (int(x), int(y))
        p1 = (int(x + w), int(y + h))
        cv2.rectangle(img, p0, p1,
                      (255, 222, 64), 3)
        cv2.putText(img, str(i + 1),
                    (int(x), int(y) - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.2, (255, 222, 64), 3)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def center(b):
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def nearest(boxes, ref):
    if not boxes:
        return None
    cx, cy = center(ref)
    size = max(ref[2], ref[3])

    def dist(b):
        bx, by = center(b)
        return ((bx - cx) ** 2
                + (by - cy) ** 2) ** 0.5
    best = min(boxes, key=dist)
    if dist(best) > 3 * size:
        return None
    return best


class Follower:
    def __init__(self, box):
        self.box = box

    def crop(self, img):
        H, W = img.shape[:2]
        cx, cy = center(self.box)
        side = max(self.box[2],
                   self.box[3]) * ZOOM
        side = int(min(max(side, 96), W, H))
        x0 = int(cx - side / 2)
        y0 = int(cy - side / 2)
        x0 = min(max(x0, 0), W - side)
        y0 = min(max(y0, 0), H - side)
        part = img[y0:y0 + side, x0:x0 + side]
        part = cv2.resize(
            part, (CROP, CROP),
            interpolation=cv2.INTER_LINEAR)
        return part, x0, y0, side / CROP

    def update(self, pts):
        # follow the mesh center; the zoom
        # size only comes from the detector
        # (relock), so it can't run away
        xs = [p[0] for p in pts[:468]]
        ys = [p[1] for p in pts[:468]]
        cx = (max(xs) + min(xs)) / 2
        cy = (max(ys) + min(ys)) / 2
        ox, oy, w, h = self.box
        ocx, ocy = center(self.box)
        a = SMOOTH
        cx = a * cx + (1 - a) * ocx
        cy = a * cy + (1 - a) * ocy
        self.box = (cx - w / 2, cy - h / 2,
                    w, h)

    def relock(self, img):
        b = nearest(find_faces(img), self.box)
        if b:
            self.box = b
            return True
        return False
