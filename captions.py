# captions.py
# Captions + questions for the clip.
# Either speech-to-text (faster-whisper,
# runs on the server) or an .srt/.vtt
# caption file you upload.

import re

TIME = re.compile(
    r"(\d+):(\d{2}):(\d{2})[.,](\d{1,3})"
    r"|(\d{2}):(\d{2})[.,](\d{1,3})")


def _secs(s):
    m = TIME.search(s)
    if not m:
        return None
    if m.group(1) is not None:
        h, mi, se, ms = m.group(1, 2, 3, 4)
    else:
        h = 0
        mi, se, ms = m.group(5, 6, 7)
    ms = (ms + "00")[:3]
    return (int(h) * 3600 + int(mi) * 60
            + int(se) + int(ms) / 1000)


def parse_subs(text):
    # works for .srt and .vtt
    segs = []
    blocks = re.split(r"\n\s*\n",
                      text.replace("\r", ""))
    for b in blocks:
        lines = [x for x in b.split("\n")
                 if x.strip()]
        for j, line in enumerate(lines):
            if "-->" in line:
                a, z = line.split("-->", 1)
                s, e = _secs(a), _secs(z)
                words = " ".join(lines[j + 1:])
                words = re.sub(r"<[^>]+>", "",
                               words).strip()
                if s is not None and words:
                    segs.append({
                        "start": s,
                        "end": e or s + 2,
                        "text": words})
                break
    return segs


def transcribe(path, max_secs):
    from faster_whisper import WhisperModel

    model = WhisperModel(
        "base.en", device="cpu",
        compute_type="int8")
    parts, _ = model.transcribe(
        path, vad_filter=True)
    segs = []
    for p in parts:
        if p.start > max_secs:
            break
        segs.append({"start": p.start,
                     "end": p.end,
                     "text": p.text.strip()})
    return segs


def parse_questions(text):
    # lines like "12.5 | Did you ...?"
    qs = []
    for line in text.splitlines():
        if "|" not in line:
            continue
        a, q = line.split("|", 1)
        try:
            qs.append((float(a), q.strip()))
        except ValueError:
            continue
    return sorted(qs)


def auto_questions(segs):
    return [(s["start"], s["text"])
            for s in segs if "?" in s["text"]]


def at(segs, t):
    for s in segs:
        if s["start"] <= t <= s["end"]:
            return s["text"]
    return ""


def question_at(qs, t):
    num, text = 0, ""
    for i, (s, q) in enumerate(qs):
        if s <= t:
            num, text = i + 1, q
    return num, text
