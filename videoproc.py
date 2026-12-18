# videoproc.py
# Pass 1: track the face in every frame.
# Pass 2: draw the overlay and save MP4
# (H.264, plays in browsers), keeping the
# original audio.

import subprocess

import cv2
import imageio_ffmpeg

import facemodel as fm
import facesignals as fs
import maskcheck as mc
from hud import Hud

MAX_W = 1280


def open_video(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if fps <= 1 or fps > 120:
        fps = 30.0
    w = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    h = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    k = min(1.0, MAX_W / max(w, 1))
    W = int(w * k) // 2 * 2
    H = int(h * k) // 2 * 2
    return cap, fps, W, H


def frames(path, max_secs):
    cap, fps, W, H = open_video(path)
    limit = int(max_secs * fps)
    i = 0
    while i < limit:
        ok, img = cap.read()
        if not ok:
            break
        if img.shape[1] != W or \
                img.shape[0] != H:
            img = cv2.resize(
                img, (W, H),
                interpolation=cv2.INTER_AREA)
        yield i, i / fps, img
        i += 1
    cap.release()


def analyze(path, max_secs, tick=None,
            tracker=None):
    cap, fps, W, H = open_video(path)
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    total = min(total or 1, max_secs * fps)
    if tracker is None:
        tracker = fm.make_tracker()
    blinks = fs.Blinks()
    rows, pts_all = [], []
    for i, t, img in frames(path, max_secs):
        rgb = cv2.cvtColor(img,
                           cv2.COLOR_BGR2RGB)
        pts, shapes, mat = fm.track(
            tracker, rgb, int(t * 1000))
        row = fs.frame_row(t, shapes, mat)
        if row["face"]:
            row["blink_rate"] = blinks.update(
                t, row["eyes_closed"])
        rows.append(row)
        pts_all.append(pts)
        if tick and i % 10 == 0:
            tick(min(i / total, 1.0))
    head_motion(rows, fps)
    mc.rolling(rows, fps)
    return rows, pts_all, fps, W, H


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


def render(path, out_path, rows, pts_all,
           fps, W, H, subject, calib,
           max_secs, tick=None):
    base, index = score(rows, calib)
    hud = Hud(W, H, fps, len(rows),
              subject, base, index, calib)
    tmp = out_path + ".video.mp4"
    gen = imageio_ffmpeg.write_frames(
        tmp, (W, H), fps=fps,
        codec="libx264",
        pix_fmt_in="bgr24",
        pix_fmt_out="yuv420p",
        macro_block_size=2,
        output_params=["-preset", "veryfast",
                       "-crf", "20"])
    gen.send(None)
    n = len(rows)
    for i, t, img in frames(path, max_secs):
        if i >= n:
            break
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
