# hudclean.py
# "Clean" style: question bar on top,
# video left, eye/lip/hand panels right,
# captions and audio waveform below.
# Output is always 1280x720.

import cv2
import numpy as np

import captions as cap
import hudtext as ht
import maskcheck as mc

OW, OH = 1280, 720
BG = (20, 18, 16)
PANEL = (34, 30, 27)
LINE = (60, 54, 48)
WHITE = (245, 245, 245)
GREY = (150, 146, 140)
DIM = (96, 92, 88)
CALM = (151, 220, 61)     # green
MID = (61, 194, 255)      # yellow
HOT = (48, 122, 255)      # orange
WAIT = (200, 170, 120)    # blue-grey
AA = cv2.LINE_AA

VID = (16, 72, 916, 512)      # x y w h
SIDE = (944, 72, 320, 512)
CAPY = 618
WAVE = (90, 666, 1100, 40)


def P(v):
    return int(round(v))


def accent(idx, calibrating):
    if calibrating or idx is None:
        return WAIT
    if idx >= 60:
        return HOT
    if idx >= 40:
        return MID
    return CALM


def conns():
    from mediapipe.tasks.python.vision \
        import FaceLandmarksConnections as F
    def ids(cs):
        return [(c.start, c.end) for c in cs]
    eyes = ids(F.FACE_LANDMARKS_LEFT_EYE) + \
        ids(F.FACE_LANDMARKS_RIGHT_EYE)
    return (ids(F.FACE_LANDMARKS_TESSELATION),
            eyes, ids(F.FACE_LANDMARKS_LIPS))


def spark(img, x, y, w, h, vals, top, col):
    vals = [v for v in vals if v is not None]
    if len(vals) < 2:
        return
    n = len(vals)
    pts = [[P(x + w * i / (n - 1)),
            P(y + h - h * min(v / top, 1.0))]
           for i, v in enumerate(vals)]
    cv2.polylines(img,
                  [np.array(pts, np.int32)],
                  False, col, 2, AA)


def fit_lines(text, size, maxw, name):
    if ht.width(text, size, name) <= maxw:
        return text
    while text and ht.width(
            text + "\u2026", size, name) > maxw:
        text = text[:-1]
    return text.rstrip() + "\u2026"


class CleanHud:
    def __init__(self, W, H, fps, n, subject,
                 asker, base, index, calib,
                 rows, pts_all, segs, qs, env):
        self.W, self.H = W, H
        self.fps, self.n = fps, n
        self.subject = subject
        self.asker = asker
        self.base = base
        self.index = index
        self.calib = calib
        self.rows = rows
        self.segs = segs
        self.qs = qs
        self.env = env
        self.tess, self.eyes, self.lips = \
            conns()
        from handmodel import connections
        self.hconn = connections()
        self._crop(pts_all)
        self._static()

    # ----- where the video goes -----
    def _crop(self, pts_all):
        x, y, w, h = VID
        A = w / h
        W, H = self.W, self.H
        xs = sorted(sum(q[0] for q in p[:468])
                    / 468 for p in pts_all if p)
        fx = xs[len(xs) // 2] if xs else W / 2
        if W / H > A:
            cw, ch = H * A, H
            cx0 = min(max(fx - cw / 2, 0), W - cw)
            cy0 = 0
        else:
            cw, ch = W, W / A
            cx0, cy0 = 0, (H - ch) / 2
        self.c = (int(cx0), int(cy0),
                  int(cw), int(ch))
        self.k = w / cw

    def to_out(self, p):
        cx0, cy0, cw, ch = self.c
        return (VID[0] + (p[0] - cx0) * self.k,
                VID[1] + (p[1] - cy0) * self.k)

    # ----- drawn once -----
    def _static(self):
        bg = np.full((OH, OW, 3), BG, np.uint8)
        sx, sy, sw, sh = SIDE
        cv2.rectangle(bg, (sx, sy),
                      (sx + sw, sy + sh),
                      PANEL, -1)
        for yy in (sy + 60, sy + 196,
                   sy + 332, sy + 438):
            cv2.line(bg, (sx, yy),
                     (sx + sw, yy), LINE, 1)
        ht.put(bg, "SIGNALS ONLY \u00b7 NOT A "
               "LIE DETECTOR", sx + 12,
               sy + sh - 6, size=10,
               name=ht.BOLD, gap=1,
               color=DIM, anchor="lb")
        # waveform base
        wx, wy, ww, wh = WAVE
        self.bars = []
        nb = len(self.env)
        for i, v in enumerate(self.env):
            bx = wx + ww * i / max(nb - 1, 1)
            bh = max(2, v * wh)
            self.bars.append(
                (P(bx), P(wy + wh / 2 - bh / 2),
                 P(wy + wh / 2 + bh / 2)))
            cv2.line(bg, (self.bars[-1][0],
                          self.bars[-1][1]),
                     (self.bars[-1][0],
                      self.bars[-1][2]),
                     DIM, 1)
        self.bg = bg

    # ----- every frame -----
    def draw(self, frame, i, t, row, pts,
             hands):
        out = self.bg.copy()
        idx = self.index[i]
        calib = t <= self.calib
        col = accent(idx, calib)
        self._video(out, frame, row, pts,
                    hands, col)
        self._top(out, t)
        self._side(out, frame, i, t, row, pts,
                   idx, calib, col)
        self._bottom(out, i, t, col)
        return out

    def _video(self, out, frame, row, pts,
               hands, col):
        x, y, w, h = VID
        cx0, cy0, cw, ch = self.c
        part = frame[cy0:cy0 + ch,
                     cx0:cx0 + cw]
        out[y:y + h, x:x + w] = cv2.resize(
            part, (w, h),
            interpolation=cv2.INTER_AREA)
        reg = out[y:y + h, x:x + w]
        if pts:
            q = [(P(a), P(b)) for a, b in
                 map(self.to_out, pts)]
            ov = reg.copy()
            for a, b in self.tess:
                cv2.line(out, q[a], q[b], col,
                         1, AA)
            reg2 = out[y:y + h, x:x + w]
            cv2.addWeighted(reg2, 0.28, ov,
                            0.72, 0, dst=reg2)
            for a, b in self.eyes + self.lips:
                cv2.line(out, q[a], q[b], col,
                         2, AA)
        for hand in hands or []:
            q = [(P(a), P(b)) for a, b in
                 map(self.to_out, hand)]
            for a, b in self.hconn:
                cv2.line(out, q[a], q[b], col,
                         2, AA)
            for p in q:
                cv2.circle(out, p, 4, WHITE,
                           -1, AA)
                cv2.circle(out, p, 4, col, 1,
                           AA)
        lab = row.get("hand_state")
        if lab:
            tw = ht.width(lab, 14, ht.BOLD)
            bx, by = x + 14, y + 14
            sub = out[by:by + 32,
                      bx:bx + tw + 40]
            sub[:] = (sub * 0.25).astype(
                np.uint8)
            cv2.circle(out, (bx + 16, by + 16),
                       5, col, -1, AA)
            ht.put(out, lab, bx + 30, by + 16,
                   size=14, name=ht.BOLD,
                   color=WHITE, anchor="lm")

    def _top(self, out, t):
        num, q = cap.question_at(self.qs, t)
        who = (self.asker or
               self.subject).upper()
        tag = f"{who}   /   " + (
            f"QUESTION {num:02d}" if num
            else "BEFORE FIRST QUESTION")
        ht.put(out, tag, 18, 12, size=11,
               name=ht.BOLD, gap=1.5,
               color=GREY)
        if q:
            q = fit_lines(q, 22, OW - 36,
                          ht.BOLD)
            ht.put(out, q, 18, 32, size=22,
                   name=ht.BOLD, color=WHITE)

    def _crop_panel(self, out, frame, pts,
                    ids, y0, h, pad):
        sx, sy, sw, sh = SIDE
        if not pts:
            ht.put(out, "No face", sx + sw / 2,
                   y0 + h / 2, size=13,
                   color=DIM, anchor="mm")
            return None
        idx = sorted({a for a, b in ids} |
                     {b for a, b in ids})
        xs = [pts[k][0] for k in idx]
        ys = [pts[k][1] for k in idx]
        cx = (max(xs) + min(xs)) / 2
        cy = (max(ys) + min(ys)) / 2
        A = sw / h
        bw = (max(xs) - min(xs)) * pad
        bh = (max(ys) - min(ys)) * pad * 2.2
        cw = max(bw, bh * A, 40)
        chh = cw / A
        x0 = int(cx - cw / 2)
        y0f = int(cy - chh / 2)
        x1, y1 = int(x0 + cw), int(y0f + chh)
        H, W = frame.shape[:2]
        if x0 < 0 or y0f < 0 or x1 > W or \
                y1 > H:
            big = cv2.copyMakeBorder(
                frame, 400, 400, 400, 400,
                cv2.BORDER_CONSTANT)
            part = big[y0f + 400:y1 + 400,
                       x0 + 400:x1 + 400]
        else:
            part = frame[y0f:y1, x0:x1]
        out[y0:y0 + h, sx:sx + sw] = cv2.resize(
            part, (sw, h),
            interpolation=cv2.INTER_LINEAR)
        k = sw / (x1 - x0)
        return lambda p: (sx + (p[0] - x0) * k,
                          y0 + (p[1] - y0f) * k)

    def _side(self, out, frame, i, t, row,
              pts, idx, calib, col):
        sx, sy, sw, sh = SIDE
        # header
        ht.put(out, "CHANGE", sx + 14, sy + 14,
               size=22, name=ht.BOLD,
               color=col)
        big = "CALIBRATING" if calib else (
            "NO FACE" if idx is None
            else f"{idx}")
        ht.put(out, big, sx + sw - 14,
               sy + 14, size=22 if not calib
               and idx is not None else 15,
               name=ht.BOLD, color=col,
               anchor="rt")
        cv2.rectangle(out, (sx + 14, sy + 46),
                      (sx + sw - 14, sy + 50),
                      LINE, -1)
        if not calib and idx is not None:
            cv2.rectangle(
                out, (sx + 14, sy + 46),
                (sx + 14 + P((sw - 28) * idx
                             / 100), sy + 50),
                col, -1)

        win = int(10 * self.fps)
        hist = self.rows[max(0, i - win):i + 1]

        # eyes
        m = self._crop_panel(out, frame, pts,
                             self.eyes, sy + 66,
                             92, 1.25)
        if m:
            for a, b in self.eyes:
                cv2.line(out, tuple(map(
                    P, m(pts[a]))), tuple(
                    map(P, m(pts[b]))), col, 2, AA)
        ht.put(out, "Eyelids", sx + 14,
               sy + 168, size=14, name=ht.BOLD,
               color=WHITE)
        spark(out, sx + 110, sy + 164, sw - 124,
              22, [r.get("eyes_closed")
                   for r in hist], 1.0, col)

        # lips
        m = self._crop_panel(out, frame, pts,
                             self.lips, sy + 202,
                             92, 1.6)
        if m:
            for a, b in self.lips:
                cv2.line(out, tuple(map(
                    P, m(pts[a]))), tuple(
                    map(P, m(pts[b]))), col, 2, AA)
        ht.put(out, "Lips", sx + 14, sy + 304,
               size=14, name=ht.BOLD,
               color=WHITE)
        spark(out, sx + 110, sy + 300, sw - 124,
              22, [r.get("mouth")
                   for r in hist], 0.35, col)

        # hands
        nh = row.get("n_hands", 0)
        ht.put(out, "Hand motion", sx + 14,
               sy + 342, size=14, name=ht.BOLD,
               color=WHITE)
        ht.put(out, f"{nh} hand" +
               ("" if nh == 1 else "s"),
               sx + sw - 14, sy + 344, size=12,
               color=col, anchor="rt")
        spark(out, sx + 14, sy + 364, sw - 28,
              48, [r.get("hand_speed")
                   for r in hist], 2.0, col)
        ht.put(out, row.get("hand_state", ""),
               sx + 14, sy + 416, size=12,
               color=GREY)

        # blink + mask
        br = row.get("blink_rate")
        b0 = self.base.get("blink_rate", 0)
        txt = "\u2014" if br is None or \
            not row.get("face") else f"{br:.0f}"
        ht.put(out, "Blink rate", sx + 14,
               sy + 446, size=12, color=GREY)
        ht.put(out, f"{txt}/min  (base {b0:.0f})",
               sx + sw - 14, sy + 446, size=12,
               name=ht.BOLD, color=WHITE,
               anchor="rt")
        ht.put(out, "Mask check", sx + 14,
               sy + 468, size=12, color=GREY)
        lab = mc.label(row.get("live"))
        ht.put(out, lab, sx + sw - 14,
               sy + 468, size=12, name=ht.BOLD,
               color=HOT if lab == "LOW"
               else WHITE, anchor="rt")

    def _bottom(self, out, i, t, col):
        line = cap.at(self.segs, t)
        if line:
            line = fit_lines(line, 22, OW - 60,
                             ht.BOLD)
            ht.put(out, line, OW / 2, CAPY,
                   size=22, name=ht.BOLD,
                   color=WHITE, anchor="mm")
        wx, wy, ww, wh = WAVE
        frac = i / max(self.n - 1, 1)
        px = wx + ww * frac
        for bx, y0, y1 in self.bars:
            if bx > px:
                break
            cv2.line(out, (bx, y0), (bx, y1),
                     WHITE, 1)
        cv2.line(out, (P(px), wy - 4),
                 (P(px), wy + wh + 4), col, 2)
        dur = self.n / self.fps
        ht.put(out, clock(t), wx - 14,
               wy + wh / 2, size=13,
               name=ht.MONO, color=GREY,
               anchor="rm")
        ht.put(out, clock(dur), wx + ww + 14,
               wy + wh / 2, size=13,
               name=ht.MONO, color=GREY,
               anchor="lm")


def clock(t):
    m = int(t // 60)
    return f"{m:02d}:{int(t % 60):02d}"
