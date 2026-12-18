# facemodel.py
# Gets MediaPipe's face model and makes
# a face tracker. Tracks a face; does not
# identify who it is.

import os

import requests

MODEL_URL = (
    "https://storage.googleapis.com/"
    "mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/"
    "face_landmarker.task"
)
LOCAL = "face_landmarker.task"
CACHE = "/tmp/face_landmarker.task"


def model_path():
    # 1) a copy in the repo, if you add one
    if os.path.exists(LOCAL):
        return LOCAL
    # 2) a copy downloaded earlier
    if os.path.exists(CACHE):
        return CACHE
    # 3) download from Google
    r = requests.get(MODEL_URL, timeout=120)
    r.raise_for_status()
    with open(CACHE, "wb") as f:
        f.write(r.content)
    return CACHE


def make_tracker():
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision

    opts = vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(
            model_asset_path=model_path()),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
        output_face_blendshapes=True,
        output_facial_transformation_matrixes
        =True,
    )
    return vision.FaceLandmarker \
        .create_from_options(opts)


def track(tracker, rgb, ms):
    # returns (points, shapes, matrix)
    # or (None, None, None) if no face
    import mediapipe as mp

    img = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb)
    res = tracker.detect_for_video(img, ms)
    if not res.face_landmarks:
        return None, None, None
    h, w = rgb.shape[:2]
    pts = [(p.x * w, p.y * h)
           for p in res.face_landmarks[0]]
    shapes = {}
    if res.face_blendshapes:
        for c in res.face_blendshapes[0]:
            shapes[c.category_name] = c.score
    mat = None
    if res.facial_transformation_matrixes:
        mat = res.facial_transformation_matrixes[0]
    return pts, shapes, mat
