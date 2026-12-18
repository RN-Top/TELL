# transcript.py
# Loads a hearing transcript and splits it
# into question -> answer pairs.

import html
import re

import requests

HEARING_2018 = (
    "https://www.govinfo.gov/content/pkg/"
    "CHRG-115shrg37801/html/"
    "CHRG-115shrg37801.htm"
)

# GPO style: "    Senator Durbin. Text..."
GPO_SPEAKER = re.compile(
    r"^\s{2,}"
    r"((?:Chairman|Senator|Mr\.|Ms\.|Mrs\."
    r"|Dr\.|Representative|Chairwoman)"
    r" [A-Z][a-z'\-]+(?: [A-Z][a-z'\-]+){0,2}"
    r"|The Chairman|The Chair)"
    r"\.\s+(.*)$"
)

# TV style: "DURBIN: Text..." or
# "Mark Zuckerberg: Text..."
TV_SPEAKER = re.compile(
    r"^\s*([A-Z][A-Za-z.'\- ]{1,30}):\s+(.*)$"
)

END_MARK = re.compile(
    r"\[Whereupon.*adjourned", re.I
)


def fetch(url):
    head = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=head,
                     timeout=60)
    r.raise_for_status()
    return r.text


def html_to_text(raw):
    m = re.search(r"<pre>(.*)</pre>",
                  raw, re.S | re.I)
    body = m.group(1) if m else raw
    body = re.sub(r"<[^>]+>", "", body)
    return html.unescape(body)


def cut_extras(text):
    # stop where the live hearing ends
    m = END_MARK.search(text)
    if m:
        text = text[:m.start()]
    # drop inserted prepared statements:
    # from "[The prepared statement..."
    # up to the next speaker line
    out = []
    skip = False
    for line in text.splitlines():
        low = line.strip().lower()
        if low.startswith("[the prepared"):
            skip = True
            continue
        if skip and GPO_SPEAKER.match(line):
            skip = False
        if not skip:
            out.append(line)
    return "\n".join(out)


def split_turns(text):
    turns = []
    for line in text.splitlines():
        m = GPO_SPEAKER.match(line)
        if not m:
            m = TV_SPEAKER.match(line)
        if m:
            turns.append({
                "speaker": m.group(1).strip(),
                "text": m.group(2).strip(),
            })
        elif turns and line.strip():
            if line.strip().isupper():
                continue  # section heading
            turns[-1]["text"] += (
                " " + line.strip()
            )
    return turns


def speakers(turns):
    count = {}
    for t in turns:
        s = t["speaker"]
        count[s] = count.get(s, 0) + 1
    return sorted(count.items(),
                  key=lambda x: -x[1])


def pair_qa(turns, witness):
    pairs = []
    for i, t in enumerate(turns):
        if t["speaker"] != witness:
            continue
        if i == 0:
            continue
        q = turns[i - 1]
        if q["speaker"] == witness:
            continue
        pairs.append({
            "n": len(pairs) + 1,
            "asker": q["speaker"],
            "q": q["text"],
            "a": t["text"],
        })
    return pairs


def load(text_or_html):
    text = text_or_html
    if "<pre" in text.lower():
        text = html_to_text(text)
    return split_turns(cut_extras(text))
