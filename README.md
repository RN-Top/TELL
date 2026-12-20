# Tell

**What the manuals claim vs. what the evidence shows.**

Tell tests the "signs of lying" taught in
lie-detector manuals against real footage of
hearings, interviews and TV politics, and
rates each sign by how well research backs it.

> Tell is **not a lie detector**. No tool can
> reliably detect lies. Tell measures behavior
> (blinks, gaze, dodged questions) and shows
> how far a person moves from their *own*
> normal. Stress, nerves, lighting and camera
> cuts all move the numbers.

## Tabs

### Face
Upload a clip (up to 90 s), pick which face to
track, and get back an MP4. Two looks:

- **Clean panels** (default): question bar on
  top, video on the left, zoomed eye and lip
  boxes with live lines, hand tracking and
  hand motion, captions, and an audio
  waveform timeline. Captions come from
  speech-to-text (faster-whisper) or an
  .srt/.vtt file; questions come from the
  captions or a list you type.
- **Neon HUD**: glowing mesh and gauges.

Both show:

- 478-point face mesh, iris rings, face lock
- Blink rate, gaze, head turn and tilt
- **Change index** (0-100): how far the face
  signals sit from the person's own baseline
  (the first seconds of the clip)
- Lip press, smile, brow raise
- **Mask check**: compares upper-face motion
  (brows, cheeks, forehead) to mouth motion
  while talking. Masks let lips move but keep
  the upper face stiff. Botox, makeup, a calm
  speaker or blurry video can look stiff too.

Phone screen recordings work: black bars are
cropped off automatically, and small or
far-away faces are found and zoomed in on.

### Transcript
Load the official 2018 Zuckerberg Senate
hearing transcript (S. Hrg. 115-683, from
govinfo.gov), or paste/upload any transcript
as `NAME: words`. Each answer is scored for:

- yes/no questions not answered yes or no
- deflections ("my team will follow up")
- answers off the question's topic
- hedging, "honestly"-type phrases, fewer
  "I" words, fewer details, each measured
  against the speaker's own average

### Rulebook
22 cues from the manuals, each with its
source, what it claims, how Tell measures it,
and an evidence rating: none, weak, mixed,
moderate, or fact (measures a dodge, not a
lie).

## Sources

- Navarro & Schafer, "Detecting Deception,"
  *FBI Law Enforcement Bulletin* 70(7), 2001
- Adams, "Statement Analysis: What Do
  Suspects' Words Really Reveal?" *FBI Law
  Enforcement Bulletin* 65(10), 1996
- Inbau, Reid, Buckley & Jayne, *Criminal
  Interrogation and Confessions* (Reid
  Technique)
- US Army Field Manual 2-22.3 (2006)
- DePaulo et al., "Cues to Deception,"
  *Psychological Bulletin* 129(1), 2003
- National Research Council, *The Polygraph
  and Lie Detection*, 2003

## How it's built

| File | Job |
|---|---|
| `app.py` | Page and tabs |
| `page_face.py` | Face tab |
| `page_text.py` | Transcript tab |
| `page_rules.py` | Rulebook tab |
| `rulebook.py` | The 22 cues + sources |
| `transcript.py` | Splits transcripts into Q&A |
| `textscore.py` | Scores each answer |
| `facefind.py` | Finds faces (YuNet), follows one |
| `facemodel.py` | MediaPipe face tracker |
| `facesignals.py` | Face scores to signals |
| `maskcheck.py` | Mask check |
| `handmodel.py`, `handsignals.py` | Hands |
| `captions.py` | Captions + questions |
| `waveform.py` | Audio waveform |
| `hudclean.py` | Clean panels look |
| `videoproc.py` | Two-pass video processing |
| `hud.py`, `hudparts.py`, `hudtext.py` | The overlay |

- Face mesh and expression scores: Google
  MediaPipe Face Landmarker (model downloads
  on first run)
- Face finding: OpenCV YuNet
  (`models/face_detection_yunet_2023mar.onnx`,
  MIT license, from opencv_zoo)
- Tell tracks faces. It never identifies who
  someone is.

## Run it

Deployed on Streamlit Cloud from this repo.
System packages are in `packages.txt`, Python
packages in `requirements.txt`.

## Status

Built December 2026 by Erin Rae Toppe. Change
index scales and mask check cutoffs are first
guesses and still being tuned on real clips.
