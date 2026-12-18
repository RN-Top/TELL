# page_face.py
# Tab 3: upload a clip, track the face,
# get back the overlay video + charts.

import os
import tempfile

import streamlit as st

import maskcheck as mc
import videoproc as vp

MAX_SECS = 90


def show():
    st.markdown(
        "Upload a short clip (up to "
        f"{MAX_SECS} s). The app tracks the "
        "face, measures each signal against "
        "the person's own first seconds, "
        "and draws the overlay.")
    up = st.file_uploader(
        "Video clip",
        type=["mp4", "mov", "m4v", "webm"])
    c1, c2 = st.columns(2)
    subject = c1.text_input(
        "Subject name", "Subject")
    calib = c2.slider(
        "Baseline seconds", 4, 20, 8,
        help="The first seconds set what "
        "is normal for this person. Pick "
        "a calm stretch if you can.")

    if up and st.button("Analyze clip",
                        type="primary"):
        run(up, subject, calib)

    res = st.session_state.get("face_res")
    if res:
        show_result(res)


def run(up, subject, calib):
    d = tempfile.mkdtemp()
    src = os.path.join(d, "in_" + up.name)
    with open(src, "wb") as f:
        f.write(up.getbuffer())
    out = os.path.join(d, "tell_overlay.mp4")

    bar = st.progress(0.0, "Loading face model")
    try:
        rows, pts, fps, W, H = vp.analyze(
            src, MAX_SECS,
            tick=lambda f: bar.progress(
                f, "Pass 1 of 2: tracking face"))
        base, index = vp.render(
            src, out, rows, pts, fps, W, H,
            subject, calib, MAX_SECS,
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
            "lip_press", "smile", "head_move"]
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
