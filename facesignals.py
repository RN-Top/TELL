# facesignals.py
# Turns MediaPipe face scores into the
# rulebook's face cues, frame by frame.

import math
from statistics import median

BLINK_ON = 0.5   # eyes this closed = blink


def avg(shapes, a, b):
    return (shapes.get(a, 0)
            + shapes.get(b, 0)) / 2


def head_angles(mat):
    # rough yaw / pitch in degrees
    if mat is None:
        return 0.0, 0.0
    r = mat
    s = max(-1.0, min(1.0, -r[2][0]))
    yaw = math.degrees(math.asin(s))
    pitch = math.degrees(
        math.atan2(r[2][1], r[2][2]))
    return yaw, pitch


def gaze_off(shapes):
    # how far eyes look away from center
    keys = [
        "eyeLookDownLeft", "eyeLookDownRight",
        "eyeLookUpLeft", "eyeLookUpRight",
        "eyeLookInLeft", "eyeLookInRight",
        "eyeLookOutLeft", "eyeLookOutRight",
    ]
    return max(shapes.get(k, 0) for k in keys)


UPPER = [
    "browInnerUp", "browOuterUpLeft",
    "browOuterUpRight", "browDownLeft",
    "browDownRight", "cheekSquintLeft",
    "cheekSquintRight", "noseSneerLeft",
    "noseSneerRight", "eyeSquintLeft",
    "eyeSquintRight", "cheekPuff",
]
MOUTH = [
    "jawOpen", "mouthSmileLeft",
    "mouthSmileRight", "mouthFunnel",
    "mouthPucker", "mouthStretchLeft",
    "mouthStretchRight", "mouthRollLower",
    "mouthRollUpper", "mouthLowerDownLeft",
    "mouthLowerDownRight",
    "mouthUpperUpLeft", "mouthUpperUpRight",
]


def upper_face(shapes):
    # brows, cheeks, nose, eye squint:
    # skin a mask can't move well
    return sum(shapes.get(k, 0)
               for k in UPPER) / len(UPPER)


def mouth_move(shapes):
    return sum(shapes.get(k, 0)
               for k in MOUTH) / len(MOUTH)


def frame_row(t, shapes, mat):
    if shapes is None:
        return {"t": t, "face": False}
    yaw, pitch = head_angles(mat)
    return {
        "t": t,
        "face": True,
        "eyes_closed": avg(
            shapes, "eyeBlinkLeft",
            "eyeBlinkRight"),
        "gaze_off": gaze_off(shapes),
        "lip_press": avg(
            shapes, "mouthPressLeft",
            "mouthPressRight"),
        "smile": avg(
            shapes, "mouthSmileLeft",
            "mouthSmileRight"),
        "brow_up": shapes.get(
            "browInnerUp", 0),
        # for the mask check
        "upper": upper_face(shapes),
        "mouth": mouth_move(shapes),
        "squint": avg(
            shapes, "cheekSquintLeft",
            "cheekSquintRight") + avg(
            shapes, "eyeSquintLeft",
            "eyeSquintRight"),
        "yaw": yaw,
        "pitch": pitch,
    }


class Blinks:
    # counts blinks and gives a rate
    # over the last `window` seconds

    def __init__(self, window=20.0):
        self.window = window
        self.closed = False
        self.times = []

    def update(self, t, eyes_closed):
        shut = eyes_closed >= BLINK_ON
        if shut and not self.closed:
            self.times.append(t)
        self.closed = shut
        return self.rate(t)

    def rate(self, t):
        start = max(0.0, t - self.window)
        n = sum(1 for x in self.times
                if x >= start)
        # short spans give wild rates, so
        # never divide by under 6 seconds
        span = max(t - start, 6.0)
        return 60.0 * n / span


SIGNALS = ["blink_rate", "gaze_off",
           "lip_press", "smile", "head_move"]


def baseline(rows, secs):
    # each signal's normal level during
    # the first `secs` seconds
    early = [r for r in rows
             if r["face"] and r["t"] <= secs]
    base = {}
    for k in SIGNALS:
        vals = [r[k] for r in early if k in r]
        base[k] = median(vals) if vals else 0
    return base


def change_index(row, base):
    # 0-100: how far this frame sits from
    # the person's own baseline. Our own
    # index, NOT a lie score.
    if not row.get("face"):
        return None
    scale = {
        "blink_rate": 15.0, "gaze_off": 0.3,
        "lip_press": 0.3, "smile": 0.3,
        "head_move": 6.0,
    }
    parts = []
    for k, s in scale.items():
        d = abs(row.get(k, 0) - base.get(k, 0))
        parts.append(min(d / s, 1.0))
    return round(100 * sum(parts) / len(parts))
