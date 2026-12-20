# handsignals.py
# Hand motion and hand position, measured
# against the face size so zoom doesn't
# change the numbers.


def centroid(hand):
    xs = [p[0] for p in hand]
    ys = [p[1] for p in hand]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def face_width(pts):
    if not pts:
        return None
    xs = [p[0] for p in pts[:468]]
    return max(xs) - min(xs)


def state(hands, fw):
    if not hands:
        return "No hands in view"
    if len(hands) == 1:
        return "One hand visible"
    if not fw:
        return "Two hands visible"
    (ax, ay) = centroid(hands[0])
    (bx, by) = centroid(hands[1])
    d = ((ax - bx) ** 2 + (ay - by) ** 2) ** .5
    r = d / fw
    if r < 0.9:
        return "Hands together"
    if r > 1.8:
        return "Hands apart"
    return "Hands near each other"


def add_motion(rows, hands_all, pts_all,
               fps):
    # hand_speed: face-widths per second,
    # smoothed over ~0.3 s
    last_fw = None
    raw = []
    for i, hands in enumerate(hands_all):
        fw = face_width(pts_all[i]) or last_fw
        last_fw = fw or last_fw
        rows[i]["n_hands"] = len(hands)
        rows[i]["hand_state"] = state(hands, fw)
        sp = 0.0
        if i > 0 and hands and \
                hands_all[i - 1] and fw:
            prev = [centroid(h) for h in
                    hands_all[i - 1]]
            moves = []
            for h in hands:
                cx, cy = centroid(h)
                d = min(((cx - px) ** 2
                         + (cy - py) ** 2) ** .5
                        for px, py in prev)
                moves.append(d)
            sp = sum(moves) / len(moves) \
                / fw * fps
        raw.append(min(sp, 5.0))
    k = max(1, int(0.3 * fps))
    for i, r in enumerate(rows):
        win = raw[max(0, i - k):i + 1]
        r["hand_speed"] = sum(win) / len(win)
