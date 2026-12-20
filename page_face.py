# page_face.py
# Tab 3: upload a clip, track the face,
# get back the overlay video + charts.

import os
import tempfile

import cv2
import streamlit as st

import captions as cp
import facefind as ff
import maskcheck as mc
import videoproc as vp

MAX_SECS = 90


def save_upload(up):
    key = f"{up.name}:{up.size}"
    saved = st.session_state.get("upload")
    if saved and saved[0] == key:
        return saved[1]
    d = tempfile.mkdtemp()
    src = os.path.join(d, "in_" + up.name)
    with open(src, "wb") as f:
        f.write(up.getbuffer())
    st.session_state["upload"] = (key, src)
    return src


def clip_secs(src):
    cap, fps, W, H = vp.open_video(src)
    n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    return min(MAX_SECS, (n or 0) / fps)


def choose_face(src):
    # show a frame with numbered faces and
    # let the user pick who to track
    dur = clip_secs(src)
    sec = st.slider(
        "Find faces at second", 0.0,
        max(dur - 0.1, 0.1), min(1.0, dur / 2),
        step=0.5)
    img = vp.grab(src, sec)
    if img is None:
        st.warning("Couldn't read the video.")
        return None, False
    boxes = ff.find_faces(img)
    st.image(ff.draw_boxes(img, boxes),
             width="stretch")
    if not boxes:
        st.warning(
            "No face found at this second. "
            "Slide to a moment where the face "
            "is clear and facing the camera.")
        return None, True
    labels = [f"Face {i + 1}"
              for i in range(len(boxes))]
    pick = st.radio("Track which face?",
                    labels, horizontal=True)
    return boxes[labels.index(pick)], True


def show():
    st.markdown(
        "Upload a short clip (up to "
        f"{MAX_SECS} s). Pick the face to "
        "track, then analyze. Each signal "
        "is measured against the person's "
        "own first seconds.")
    up = st.file_uploader(
        "Video clip",
        type=["mp4", "mov", "m4v", "webm"])
    target = None
    if up:
        src = save_upload(up)
        target, ok = choose_face(src)
    c1, c2 = st.columns(2)
    subject = c1.text_input(
        "Subject name", "Subject")
    asker = c2.text_input(
        "Interviewer (optional)", "")
    c3, c4 = st.columns(2)
    calib = c3.slider(
        "Baseline seconds", 4, 20, 8,
        help="The first seconds set what "
        "is normal for this person. Pick "
        "a calm stretch if you can.")
    style = c4.radio(
        "Look", ["Clean panels", "Neon HUD"],
        horizontal=True)
    hands = st.checkbox("Track hands", True)
    capmode = st.radio(
        "Captions",
        ["Auto (speech to text)",
         "Upload .srt or .vtt", "None"],
        horizontal=True)
    subfile = None
    if capmode.startswith("Upload"):
        subfile = st.file_uploader(
            "Caption file", type=["srt", "vtt"])
    qtext = st.text_area(
        "Questions (optional)",
        placeholder="One per line, like:\n"
        "3.5 | What was the extent of your "
        "relationship?",
        help="Leave empty to use questions "
        "found in the captions (lines with "
        "a question mark).")

    if up and st.button("Analyze clip",
                        type="primary"):
        opts = {
            "asker": asker, "hands": hands,
            "style": "clean" if style.startswith(
                "Clean") else "neon",
            "capmode": capmode,
            "subs": subfile.read().decode(
                "utf-8", "ignore")
            if subfile else "",
            "qtext": qtext,
        }
        run(src, subject, calib, target, opts)

    res = st.session_state.get("face_res")
    if res:
        show_result(res)


def get_captions(src, opts):
    mode = opts["capmode"]
    if mode.startswith("Upload"):
        return cp.parse_subs(opts["subs"])
    if mode.startswith("Auto"):
        try:
            with st.spinner(
                    "Writing captions from the "
                    "audio (first run downloads "
                    "the speech model)..."):
                return cp.transcribe(
                    src, MAX_SECS)
        except Exception as e:
            st.warning(
                f"Captions skipped: {e}")
    return []


def run(src, subject, calib, target, opts):
    out = os.path.join(
        os.path.dirname(src), "tell_overlay.mp4")
    segs = get_captions(src, opts)
    qs = cp.parse_questions(opts["qtext"]) \
        or cp.auto_questions(segs)

    bar = st.progress(0.0, "Loading models")
    try:
        rows, pts, fps, W, H, hands = \
            vp.analyze(
                src, MAX_SECS, target=target,
                hands=opts["hands"],
                tick=lambda f: bar.progress(
                    f, "Pass 1 of 2: tracking"))
        base, index = vp.render(
            src, out, rows, pts, fps, W, H,
            subject, calib, MAX_SECS,
            style=opts["style"],
            hands_all=hands,
            asker=opts["asker"],
            segs=segs, qs=qs,
            tick=lambda f: bar.progress(
                f, "Pass 2 of 2: drawing"))
    except Exception as e:
        bar.empty()
        st.error(f"Something failed: {e}")
        return
    bar.empty()
    with open(out, "rb") as f:
        video = f.read()
    st.session_state["face_res"] = {
        "video": video, "rows": rows,
        "base": base, "index": index,
        "calib": calib, "fps": fps,
        "mask": mc.summary(rows, fps),
        "segs": segs,
    }


def show_result(res):
    st.video(res["video"])
    st.download_button(
        "Download video", res["video"],
        "tell_overlay.mp4", "video/mp4")

    rows = res["rows"]
    seen = [r for r in rows if r["face"]]
    pct = 100 * len(seen) / max(len(rows), 1)
    idx = [v for v in res["index"]
           if v is not None]
    c1, c2, c3 = st.columns(3)
    c1.metric("Face found", f"{pct:.0f}%")
    c2.metric("Avg change index",
              f"{sum(idx) / len(idx):.0f}"
              if idx else "\u2014")
    c3.metric("Peak change index",
              max(idx) if idx else "\u2014")
    st.caption(
        "Change index = how far the face "
        "signals moved from this person's "
        "own baseline (0-100). It's our own "
        "measure, not a lie score. Stress, "
        "lighting and camera cuts move it.")

    show_mask(res)

    keys = ["blink_rate", "gaze_off",
            "lip_press", "smile", "head_move",
            "hand_speed"]
    pick = st.multiselect(
        "Signals to chart", keys,
        default=["blink_rate"])
    data = {"t": [r["t"] for r in rows]}
    for k in pick:
        data[k] = [r.get(k) for r in rows]
    if pick:
        st.line_chart(data, x="t", y=pick)

    with st.expander("Baseline values"):
        st.json({k: round(v, 3) for k, v in
                 res["base"].items()})


def show_mask(res):
    m = res.get("mask")
    if not m:
        return
    st.subheader("Mask check")
    if m["flag"]:
        st.warning(m["verdict"])
    else:
        st.info(m["verdict"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Talking time",
              f"{m['talk_secs']} s")
    r = m["ratio"]
    c2.metric("Upper vs mouth motion",
              "\u2014" if r is None else r)
    sr = m["smile_reach"]
    c3.metric("Smile reaches eyes",
              "\u2014" if sr is None
              else f"{sr:+.2f}")
    with st.expander("How the mask check works"):
        st.markdown(
            "A mask lets the eyes and lips "
            "move, but the skin over the "
            "brows, cheeks and forehead "
            "stays stiff. While the person "
            "talks, we compare upper-face "
            "motion to mouth motion. Under "
            f"{mc.LOW} is flagged LOW. We also "
            "check whether smiles squint the "
            "cheeks and eyes, as real smiles "
            "do. These cutoffs are first "
            "guesses, not tested on real "
            "masks yet. Botox, filler, heavy "
            "makeup, a very calm speaker or "
            "blurry TV video can also look "
            "stiff.")
