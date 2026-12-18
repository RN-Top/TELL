# hud.py
# Draws the full overlay on each frame.
# Layout is designed at 1280x720 and
# scaled to the video's size.

import math

import cv2
import numpy as np

import hudparts as hp
import hudtext as ht
import maskcheck as mc


def _conns():
    from mediapipe.tasks.python.vision \
        import FaceLandmarksConnections as F
    tess = [(c.start, c.end) for c in
            F.FACE_LANDMARKS_TESSELATION]
    cont = [(c.start, c.end) for c in
            F.FACE_LANDMARKS_CONTOURS]
    return tess, cont


def clock(t):
    m = int(t // 60)
    return f"{m:02d}:{t - 60 * m:04.1f}"


class Hud:
    def __init__(self, W, H, fps, n,
                 subject, base, index,
                 calib, swap=False):
        self.swap = swap
        self.W, self.H = W, H
        self.fps, self.n = fps, n
        self.subject = subject
        self.base = base
        self.index = index
        self.calib = calib
        self.s = min(W / 1280, H / 720)
        self.tess, self.cont = _conns()
        self._layout()
        self._static()

    def S(self, v):
        return v * self.s

    def _layout(self):
        S, W, H = self.S, self.W, self.H
        m = S(24)
        self.m = m
        lw, rw = S(250), S(270)
        if self.swap:
            # face sits on the right, so put
            # the big gauge on the left
            self.right = (m, S(84), rw, S(432))
            self.left = (W - m - lw, S(84),
                         lw, S(318))
        else:
            self.left = (m, S(84), lw, S(318))
            self.right = (W - m - rw, S(84),
                          rw, S(432))
        bh = S(78)
        self.bottom = (m, H - m - bh,
                       W - 2 * m, bh)
        self.chip_l = (m, S(22), S(372), S(42))
        cw = S(312)
        self.chip_r = (W - m - cw, S(22),
                       cw, S(42))
        x, y, w, h = self.right
        self.ring_c = (x + w / 2, y + S(152))
        self.ring_r = S(98)
        bx, by, bw, bh = self.bottom
        self.tl = (bx + S(250), by + S(38),
                   bw - S(250) - S(150),
                   S(28))

    def _boxes(self):
        return [self.left, self.right,
                self.bottom, self.chip_l,
                self.chip_r]

    def _static(self):
        S, W, H = self.S, self.W, self.H
        mask = np.zeros((H, W), np.uint8)
        for (x, y, w, h) in self._boxes():
            hp.round_rect_fill(
                mask, x, y, w, h, S(12))
        self.mask3 = (mask > 0)[..., None]

        st = np.zeros((H, W, 3), np.uint8)
        for (x, y, w, h) in self._boxes():
            hp.round_rect_line(
                st, x, y, w, h, S(12),
                hp.CYAN_DIM, 1)
        cx, cy = self.ring_c
        hp.ring_ticks(st, cx, cy,
                      self.ring_r + S(18),
                      hp.CYAN_DIM)
        self._static_text(st)
        self.static = st

        # vignette + teal grade
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot((xx - W / 2) / (W / 2),
                     (yy - H / 2) / (H / 2))
        v = np.clip(1.08 - 0.32 * d ** 2,
                    0.55, 1.0)
        v = (v * 255).astype(np.uint8)
        self.vig = cv2.merge([v, v, v])
        self.M = np.array([
            [0.92, 0.10, 0.02],
            [0.04, 0.90, 0.04],
            [0.00, 0.08, 0.84],
        ], np.float32)

    def _static_text(self, st):
        S = self.S
        cap = dict(size=S(11), name=ht.BOLD,
                   gap=S(1.6),
                   color=hp.GREY)
        x, y, w, h = self.chip_l
        cv2.circle(st, (hp.P(x + S(22)),
                        hp.P(y + h / 2)),
                   hp.P(S(7)), hp.CYAN, 2,
                   hp.AA)
        ht.put(st, "TELL", x + S(38),
               y + h / 2, size=S(18),
               name=ht.BOLD, gap=S(3),
               color=hp.WHITE, anchor="lm")
        ht.put(st, "BEHAVIORAL SIGNAL TRACKER",
               x + S(116), y + h / 2,
               anchor="lm", **cap)
        x, y, w, h = self.chip_r
        ht.put(st, "SIGNALS ONLY \u00b7 "
               "NOT A LIE DETECTOR",
               x + w / 2, y + h / 2,
               anchor="mm", size=S(11),
               name=ht.BOLD, gap=S(1.6),
               color=hp.AMBER)

        x, y, w, h = self.left
        ht.put(st, "EYES & HEAD", x + S(18),
               y + S(18), **cap)
        ht.put(st, "BLINK RATE", x + S(18),
               y + S(120), **cap)
        ht.put(st, "GAZE OFF-CENTER",
               x + S(18), y + S(196), **cap)
        ht.put(st, "HEAD TURN", x + S(18),
               y + S(250), **cap)
        ht.put(st, "HEAD TILT", x + S(135),
               y + S(250), **cap)

        x, y, w, h = self.right
        ht.put(st, "CHANGE INDEX", x + S(18),
               y + S(18), **cap)
        for i, lab in enumerate(
                ["LIP PRESS", "SMILE",
                 "BROW RAISE"]):
            ht.put(st, lab, x + S(18),
                   y + S(290) + i * S(32),
                   **cap)
        ht.put(st, "MASK CHECK", x + S(18),
               y + S(390), **cap)

        x, y, w, h = self.bottom
        ht.put(st, "SUBJECT", x + S(18),
               y + S(16), **cap)
        ht.put(st, self.subject.upper()[:22],
               x + S(18), y + S(36),
               size=S(20), name=ht.BOLD,
               color=hp.WHITE)
        tx, ty, tw, th = self.tl
        dur = self.n / self.fps
        frac = min(self.calib / max(dur, 1e-6),
                   1.0)
        cv2.rectangle(
            st, (hp.P(tx), hp.P(ty)),
            (hp.P(tx + tw * frac),
             hp.P(ty + th)),
            (60, 48, 20), -1)
        ht.put(st, "CHANGE OVER CLIP", tx,
               y + S(16), **cap)
        ht.put(st, "BASELINE", tx + S(4),
               ty + th - S(4), size=S(9),
               name=ht.BOLD, gap=S(1),
               color=hp.GREY, anchor="lb")

    # ---------- per frame ----------

    def draw(self, frame, i, t, row, pts):
        S = self.S
        g = cv2.transform(frame, self.M)
        g = cv2.multiply(g, self.vig,
                         scale=1 / 255)
        dark = cv2.convertScaleAbs(g,
                                   alpha=0.28)
        np.copyto(g, dark, where=self.mask3)

        fx = self.static.copy()
        face = bool(row.get("face"))
        idx = self.index[i]
        hot = idx is not None and idx >= 60
        accent = hp.AMBER if hot else hp.CYAN
        if face and pts is not None:
            self._mesh(fx, pts)
        self._gauges(fx, t, row, idx, accent)
        self._timeline(fx, i)

        small = cv2.resize(
            fx, (self.W // 4, self.H // 4),
            interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0),
                                 S(3) + 1)
        glow = cv2.resize(
            small, (self.W, self.H),
            interpolation=cv2.INTER_LINEAR)
        out = cv2.addWeighted(g, 1.0, glow,
                              0.9, 0)
        out = cv2.add(out, fx)
        self._numbers(out, t, row, idx,
                      accent, pts)
        return out

    def _mesh(self, fx, pts):
        S = self.S
        p = [(hp.P(x), hp.P(y)) for x, y in pts]
        for a, b in self.tess:
            cv2.line(fx, p[a], p[b], hp.MESH,
                     1, hp.AA)
        for a, b in self.cont:
            cv2.line(fx, p[a], p[b],
                     hp.CYAN_DIM, 1, hp.AA)
        for q in p[:468]:
            cv2.circle(fx, q, 1, hp.CYAN_DIM,
                       -1, hp.AA)
        if len(p) >= 478:
            for c, e in ((468, 469),
                         (473, 474)):
                r = math.dist(pts[c], pts[e])
                cv2.circle(fx, p[c],
                           max(hp.P(r), 2),
                           hp.CYAN, 1, hp.AA)
                cv2.circle(fx, p[c], 2,
                           hp.WHITE, -1, hp.AA)
        xs = [q[0] for q in p[:468]]
        ys = [q[1] for q in p[:468]]
        pad = S(14)
        x0, x1 = min(xs) - pad, max(xs) + pad
        y0, y1 = min(ys) - pad, max(ys) + pad
        n = max(S(18), (x1 - x0) * 0.12)
        hp.brackets(fx, x0, y0, x1, y1, n,
                    hp.CYAN, max(1, hp.P(S(2))))
        self.box = (x0, y0, x1, y1)

    def _gauges(self, fx, t, row, idx, accent):
        S = self.S
        cx, cy = self.ring_c
        r = self.ring_r
        th = max(2, hp.P(S(9)))
        if t <= self.calib:
            hp.spinner(fx, cx, cy, r, t,
                       hp.CYAN, th)
        elif idx is None:
            hp.ring(fx, cx, cy, r, 0,
                    accent, th)
        else:
            hp.ring(fx, cx, cy, r, idx / 100,
                    accent, th)

        x, y, w, h = self.right
        face = row.get("face")
        keys = ["lip_press", "smile", "brow_up"]
        for k_i, k in enumerate(keys):
            v = row.get(k, 0) if face else 0
            hp.bar(fx, x + S(18),
                   y + S(306) + k_i * S(32),
                   w - S(90), S(4), v, hp.CYAN)
        mv = mc.bar_value(row) if face \
            else None
        mcol = hp.CYAN
        if mv is not None and \
                row["live"] < mc.LOW:
            mcol = hp.AMBER
        hp.bar(fx, x + S(18), y + S(406),
               w - S(90), S(4), mv or 0, mcol)

        x, y, w, h = self.left
        ey = y + S(70)
        closed = row.get("eyes_closed", 0)
        for k_i in range(2):
            ex = x + S(70) + k_i * S(110)
            hp.ring(fx, ex, ey, S(26),
                    1 - closed if face else 0,
                    hp.CYAN, max(1, hp.P(S(3))))
            cv2.circle(fx, (hp.P(ex), hp.P(ey)),
                       hp.P(S(7)), hp.CYAN_DIM,
                       1, hp.AA)
        gz = row.get("gaze_off", 0) if face \
            else 0
        hp.bar(fx, x + S(18), y + S(214),
               w - S(36), S(4), gz, hp.CYAN)

    def _timeline(self, fx, i):
        tx, ty, tw, th = self.tl
        hp.timeline(fx, tx, ty, tw, th,
                    self.index, 0, hp.CYAN)
        px = tx + tw * i / max(self.n - 1, 1)
        hp.playhead(fx, px, ty, th, hp.WHITE)

    def _numbers(self, out, t, row, idx,
                 accent, pts):
        S = self.S
        face = row.get("face")
        cx, cy = self.ring_c
        if t <= self.calib:
            big, sub = "\u2014", "CALIBRATING"
        elif idx is None:
            big, sub = "\u2014", "NO FACE"
        else:
            big, sub = f"{idx}", "VS. OWN BASELINE"
        ht.put(out, big, cx, cy - S(8),
               size=S(58), name=ht.MONOB,
               color=hp.WHITE, anchor="mm")
        ht.put(out, sub, cx, cy + S(36),
               size=S(10), name=ht.BOLD,
               gap=S(1.6), color=accent,
               anchor="mm")

        x, y, w, h = self.left
        br = row.get("blink_rate")
        txt = f"{br:.0f}" if face and \
            br is not None else "\u2014"
        n = ht.put(out, txt, x + S(18),
                   y + S(138), size=S(34),
                   name=ht.MONOB,
                   color=hp.WHITE)
        ht.put(out, "/min", x + S(24) + n,
               y + S(160), size=S(12),
               color=hp.GREY)
        b = self.base.get("blink_rate", 0)
        ht.put(out, f"base {b:.0f}",
               x + w - S(18), y + S(160),
               size=S(12), name=ht.MONO,
               color=hp.CYAN, anchor="rt")
        gz = row.get("gaze_off", 0) if face \
            else 0
        ht.put(out, f"{100 * gz:.0f}%",
               x + w - S(18), y + S(196),
               size=S(11), name=ht.MONO,
               color=hp.WHITE, anchor="rt")
        yaw = row.get("yaw", 0) if face else 0
        pit = row.get("pitch", 0) if face \
            else 0
        ht.put(out, f"{yaw:+.0f}\u00b0",
               x + S(18), y + S(268),
               size=S(24), name=ht.MONOB,
               color=hp.WHITE)
        ht.put(out, f"{pit:+.0f}\u00b0",
               x + S(135), y + S(268),
               size=S(24), name=ht.MONOB,
               color=hp.WHITE)

        x, y, w, h = self.right
        for k_i, k in enumerate(
                ["lip_press", "smile",
                 "brow_up"]):
            v = row.get(k, 0) if face else 0
            ht.put(out, f"{100 * v:.0f}",
                   x + w - S(18),
                   y + S(300) + k_i * S(32),
                   size=S(12), name=ht.MONO,
                   color=hp.WHITE, anchor="rt")
        lv = row.get("live") if face else None
        lab = mc.label(lv)
        ht.put(out, lab, x + w - S(18),
               y + S(400), size=S(11),
               name=ht.BOLD, gap=S(1),
               color=hp.AMBER if lab == "LOW"
               else hp.WHITE, anchor="rt")

        bx, by, bw, bh = self.bottom
        dur = self.n / self.fps
        ht.put(out, clock(t), bx + bw - S(18),
               by + S(30), size=S(18),
               name=ht.MONOB, color=hp.WHITE,
               anchor="rt")
        ht.put(out, "/ " + clock(dur),
               bx + bw - S(18), by + S(54),
               size=S(11), name=ht.MONO,
               color=hp.GREY, anchor="rt")

        if face and pts is not None:
            x0, y0, x1, y1 = self.box
            ht.put(out, "FACE LOCK \u00b7 478 PTS",
                   x0, y0 - S(8), size=S(10),
                   name=ht.BOLD, gap=S(1.4),
                   color=hp.CYAN, anchor="lb")
        else:
            self._pill(out, "NO FACE \u00b7 "
                       "FRAME NOT SCORED")

    def _pill(self, out, text):
        S = self.S
        tw = ht.width(text, S(12), ht.BOLD,
                      S(2))
        w, h = tw + S(40), S(34)
        x = (self.W - w) / 2
        y = S(26)
        x0, y0 = hp.P(x), hp.P(y)
        x1, y1 = hp.P(x + w), hp.P(y + h)
        roi = out[y0:y1, x0:x1]
        out[y0:y1, x0:x1] = \
            cv2.convertScaleAbs(roi, alpha=0.25)
        hp.round_rect_line(out, x, y, w, h,
                           S(8), hp.AMBER, 1)
        ht.put(out, text, x + w / 2,
               y + h / 2, size=S(12),
               name=ht.BOLD, gap=S(2),
               color=hp.AMBER, anchor="mm")
