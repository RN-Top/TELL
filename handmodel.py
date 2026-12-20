# handmodel.py
# MediaPipe hand tracker: 21 points per
# hand, up to 2 hands.

import os

import requests

HAND_URL = (
    "https://storage.googleapis.com/"
    "mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/"
    "hand_landmarker.task"
)
LOCAL = "hand_landmarker.task"
CACHE = "/tmp/hand_landmarker.task"


def model_path():
    if os.path.exists(LOCAL):
        return LOCAL
    if os.path.exists(CACHE):
        return CACHE
    r = requests.get(HAND_URL, timeout=120)
    r.raise_for_status()
    with open(CACHE, "wb") as f:
        f.write(r.content)
    return CACHE


def make_hands():
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision

    opts = vision.HandLandmarkerOptions(
        base_options=mpt.BaseOptions(
            model_asset_path=model_path()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
    )
    return vision.HandLandmarker \
        .create_from_options(opts)


def track_hands(tracker, rgb, ms):
    # list of hands, each 21 (x, y) pixels
    import mediapipe as mp

    img = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb)
    res = tracker.detect_for_video(img, ms)
    h, w = rgb.shape[:2]
    return [[(p.x * w, p.y * h) for p in hand]
            for hand in res.hand_landmarks]


def connections():
    from mediapipe.tasks.python.vision \
        import HandLandmarksConnections as C
    return [(c.start, c.end)
            for c in C.HAND_CONNECTIONS]
