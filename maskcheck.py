# maskcheck.py
# Mask check (spoof detection idea):
# a mask lets the eyes and mouth move,
# but the brows, cheeks and forehead stay
# stiff, and smiles don't reach the eyes.
#
# Thresholds are first guesses. Botox,
# heavy makeup, a calm speaker or blurry
# video can also look "stiff".

from statistics import median, pstdev

WINDOW = 3.0     # seconds per check
TALK = 0.012     # mouth movement = talking
LOW = 0.15       # upper/mouth ratio: stiff
SOME = 0.30      # upper/mouth ratio: a bit
FULL = 0.60      # ratio shown as a full bar


def rolling(rows, fps):
    k = max(2, int(WINDOW * fps))
    for i, r in enumerate(rows):
        r["live"] = None
        if not r.get("face"):
            continue
        win = [x for x in rows[max(0, i - k):
                               i + 1]
               if x.get("face")]
        if len(win) < k // 2:
            continue
        up = pstdev(x["upper"] for x in win)
        mo = pstdev(x["mouth"] for x in win)
        if mo < TALK:
            continue
        r["live"] = up / mo


def bar_value(r):
    v = r.get("live")
    if v is None:
        return None
    return min(v / FULL, 1.0)


def label(v):
    if v is None:
        return "\u2014"
    if v < LOW:
        return "LOW"
    if v < SOME:
        return "STIFF"
    return "OK"


def smile_reach(rows):
    # do the cheeks/eyes squint more when
    # the mouth smiles? (real smiles do)
    face = [r for r in rows if r.get("face")]
    on = [r["squint"] for r in face
          if r["smile"] >= 0.3]
    off = [r["squint"] for r in face
           if r["smile"] < 0.15]
    if len(on) < 10 or len(off) < 10:
        return None
    return median(on) - median(off)


def summary(rows, fps):
    vals = [r["live"] for r in rows
            if r.get("live") is not None]
    talk_secs = len(vals) / fps
    out = {
        "talk_secs": round(talk_secs, 1),
        "ratio": None,
        "smile_reach": smile_reach(rows),
        "verdict": "",
        "flag": False,
    }
    if talk_secs < 3:
        out["verdict"] = (
            "Not enough talking on camera "
            "to judge.")
        return out
    ratio = median(vals)
    out["ratio"] = round(ratio, 2)
    sr = out["smile_reach"]
    cold = sr is not None and sr < 0.02
    if ratio < LOW:
        out["flag"] = True
        out["verdict"] = (
            "Upper face barely moved while "
            "the mouth talked. That fits a "
            "mask, but also Botox, filler, "
            "heavy makeup or blurry video.")
    elif ratio < SOME or cold:
        out["verdict"] = (
            "Upper face a bit stiff. Common "
            "in calm speakers; worth a closer "
            "look only with other signs.")
    else:
        out["verdict"] = (
            "Normal-looking face movement: "
            "brows and cheeks move with "
            "speech.")
    if cold:
        out["verdict"] += (
            " Smiles didn't reach the "
            "cheeks or eyes.")
    return out
