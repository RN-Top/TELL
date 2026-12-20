# waveform.py
# Loudness of the clip's audio, for the
# waveform strip.

import subprocess

import imageio_ffmpeg
import numpy as np


def envelope(path, secs, bins):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-v", "error", "-i", path,
           "-t", f"{secs:.3f}", "-vn",
           "-ac", "1", "-ar", "8000",
           "-f", "s16le", "-"]
    r = subprocess.run(cmd,
                       capture_output=True)
    a = np.frombuffer(r.stdout, np.int16)
    if a.size < bins:
        return [0.0] * bins
    a = np.abs(a.astype(np.float32))
    chunks = np.array_split(a, bins)
    v = np.array([c.max() for c in chunks])
    top = np.percentile(v, 98) or 1.0
    return list(np.clip(v / top, 0, 1))
