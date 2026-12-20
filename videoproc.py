# videoproc.py
# Pass 1: track the face in every frame.
# Pass 2: draw the overlay and save MP4
# (H.264, plays in browsers), keeping the
# original audio.

import subprocess

import cv2
import imageio_ffmpeg

import facefind as ff
import facemodel as fm
import facesignals as fs
import handmodel as hm
import handsignals as hs_
import hudclean as hc
import maskcheck as mc
import waveform as wf
from hud import Hud

MAX_W = 1280


_crops = {}


def content_box(path):
    # finds the real picture inside black
    # bars (phone screen recordings)
    if path in _crops:
        return _crops[path]
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)
            or 0)
    picks = [int(n * f) for f in
             (0.05, 0.2, 0.4, 0.6, 0.8)] \
        if n > 10 else [0]
    box = None
    found = []
    for p in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, p)
        ok, img = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(img,
                         cv2.COLOR_BGR2GRAY)
        bright = g > 18
        rows = bright.mean(axis=1) > 0.02
        cols = bright.mean(axis=0) > 0.02
        if not rows.any() or not cols.any():
            continue
        y0 = rows.argmax()
        y1 = len(rows) - rows[::-1].argmax()
        x0 = cols.argmax()
        x1 = len(cols) - cols[::-1].argmax()
        found.append((x0, y0, x1, y1))
        H, W = g.shape
    cap.release()
    if found:
        # middle value of each edge, so one
        # odd frame can't spoil the crop
        box = tuple(
            int(sorted(b[i] for b in found)
                [len(found) // 2])
            for i in range(4))
    if box is not None:
        x0, y0, x1, y1 = box
        area = (x1 - x0) * (y1 - y0)
        if area > 0.9 * W * H or \
                area < 0.05 * W * H:
            box = None
    _crops[path] = box
    return box


def open_video(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if fps <= 1 or fps > 120:
        fps = 30.0
    # real size from a frame (phones store
    # rotation separately from width/height)
    ok, img = cap.read()
    cap.release()
    cap = cv2.VideoCapture(path)
    if not ok:
        return cap, fps, 2, 2
    h, w = img.shape[:2]
    box = content_box(path)
    if box:
        w = box[2] - box[0]
        h = box[3] - box[1]
    k = min(1.0, MAX_W / max(w, 1))
    W = max(int(w * k) // 2 * 2, 2)
    H = max(int(h * k) // 2 * 2, 2)
    return cap, fps, W, H


def frames(path, max_secs):
    cap, fps, W, H = open_video(path)
    box = content_box(path)
    limit = int(max_secs * fps)
    i = 0
    while i < limit:
        ok, img = cap.read()
        if not ok:
            break
        if box:
            x0, y0, x1, y1 = box
            img = img[y0:y1, x0:x1]
        if img.shape[1] != W or \
                img.shape[0] != H:
            img = cv2.resize(
                img, (W, H),
                interpolation=cv2.INTER_AREA)
        yield i, i / fps, img
        i += 1
    cap.release()


def grab(path, sec):
    # one frame (same size as analysis)
    last = None
    for i, t, img in frames(path, sec + 0.05):
        last = img
    return last


def pick_start(img, target):
    faces = ff.find_faces(img)
    if not faces:
        return None
    if target is None:
        return max(faces,
                   key=lambda b: b[2] * b[3])
    return ff.nearest(faces, target)


def analyze(path, max_secs, tick=None,
            tracker=None, target=None,
            hands=True, hand_tracker=None):
    cap, fps, W, H = open_video(path)
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    total = min(total or 1, max_secs * fps)
    if tracker is None:
        tracker = fm.make_tracker()
    if hands and hand_tracker is None:
        hand_tracker = hm.make_hands()
    blinks = fs.Blinks()
    rows, pts_all, hands_all = [], [], []
    fol = None
    for i, t, img in frames(path, max_secs):
        pts = shapes = mat = None
        if fol is None:
            b = pick_start(img, target)
            if b:
                fol = ff.Follower(b)
        if fol is not None:
            part, x0, y0, k = fol.crop(img)
            rgb = cv2.cvtColor(
                part, cv2.COLOR_BGR2RGB)
            pts, shapes, mat = fm.track(
                tracker, rgb, int(t * 1000))
            if pts:
                pts = [(x0 + x * k, y0 + y * k)
                       for x, y in pts]
                fol.update(pts)
                # re-check the box every ~1 s
                if i % max(int(fps), 1) == 0:
                    fol.relock(img)
            else:
                fol.relock(img)
        row = fs.frame_row(t, shapes, mat)
        if row["face"]:
            row["blink_rate"] = blinks.update(
                t, row["eyes_closed"])
        hs = []
        if hands:
            rgb = cv2.cvtColor(
                img, cv2.COLOR_BGR2RGB)
            hs = hm.track_hands(
                hand_tracker, rgb, int(t * 1000))
        rows.append(row)
        pts_all.append(pts)
        hands_all.append(hs)
        if tick and i % 10 == 0:
            tick(min(i / total, 1.0))
    head_motion(rows, fps)
    mc.rolling(rows, fps)
    hs_.add_motion(rows, hands_all, pts_all,
                   fps)
    return rows, pts_all, fps, W, H, hands_all


def head_motion(rows, fps):
    # degrees per second, over ~0.5 s
    k = max(1, int(fps / 2))
    for i, r in enumerate(rows):
        if not r["face"]:
            continue
        j = max(0, i - k)
        p = rows[j]
        if not p["face"] or j == i:
            r["head_move"] = 0.0
            continue
        d = abs(r["yaw"] - p["yaw"]) + \
            abs(r["pitch"] - p["pitch"])
        r["head_move"] = d * fps / (i - j)


def score(rows, calib):
    base = fs.baseline(rows, calib)
    index = []
    for r in rows:
        if r["t"] <= calib:
            index.append(None)
        else:
            index.append(
                fs.change_index(r, base))
    return base, index


def face_on_right(pts_all, W):
    xs = sorted(sum(p[0] for p in pts[:468])
                / 468 for pts in pts_all if pts)
    if not xs:
        return False
    return xs[len(xs) // 2] > W / 2


def render(path, out_path, rows, pts_all,
           fps, W, H, subject, calib,
           max_secs, tick=None, style="clean",
           hands_all=None, asker="",
           segs=None, qs=None):
    base, index = score(rows, calib)
    n = len(rows)
    hands_all = hands_all or [[]] * n
    if style == "clean":
        env = wf.envelope(path, n / fps,
                          hc.WAVE[2] // 3)
        hud = hc.CleanHud(
            W, H, fps, n, subject, asker,
            base, index, calib, rows, pts_all,
            segs or [], qs or [], env)
        size = (hc.OW, hc.OH)
    else:
        hud = Hud(W, H, fps, n,
                  subject, base, index, calib,
                  swap=face_on_right(pts_all, W))
        size = (W, H)
    tmp = out_path + ".video.mp4"
    gen = imageio_ffmpeg.write_frames(
        tmp, size, fps=fps,
        codec="libx264",
        pix_fmt_in="bgr24",
        pix_fmt_out="yuv420p",
        macro_block_size=2,
        output_params=["-preset", "veryfast",
                       "-crf", "20"])
    gen.send(None)
    for i, t, img in frames(path, max_secs):
        if i >= n:
            break
        if style == "clean":
            out = hud.draw(img, i, t, rows[i],
                           pts_all[i],
                           hands_all[i])
        else:
            out = hud.draw(img, i, t, rows[i],
                           pts_all[i])
        gen.send(out.tobytes())
        if tick and i % 10 == 0:
            tick(min(i / n, 1.0))
    gen.close()
    add_audio(tmp, path, out_path,
              n / fps)
    return base, index


def add_audio(video, source, out, secs):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-i", video,
           "-i", source, "-t", f"{secs:.3f}",
           "-map", "0:v", "-map", "1:a?",
           "-c:v", "copy", "-c:a", "aac",
           "-shortest", out]
    r = subprocess.run(cmd,
                       capture_output=True)
    if r.returncode != 0:
        # no audio? keep the silent video
        import shutil
        shutil.copy(video, out)
