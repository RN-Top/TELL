# textscore.py
# Counts word-level cues in each answer.
# Each count links to a rule id in
# rulebook.py. Nothing here says "lie".

import re
from statistics import median

HEDGES = [
    "i think", "i believe", "i'm not sure",
    "i am not sure", "i don't know",
    "i do not know", "probably", "maybe",
    "sort of", "kind of", "generally",
    "i'd have to", "i would have to",
    "my understanding", "as far as i know",
    "i don't remember", "i do not remember",
]

HONESTY = [
    "to be honest", "honestly", "frankly",
    "truthfully", "to tell you the truth",
    "candidly", "believe me",
]

DEFLECT = [
    "follow up", "follow-up", "my team",
    "get back to you", "get back to",
    "have my team", "i'm not familiar",
    "i am not familiar", "i'd have to check",
    "i would have to check", "take that",
    "look into", "i'd have to get back",
]

SELF = {"i", "i'm", "i've", "i'd", "i'll",
        "me", "my", "myself", "mine"}

STOP = set("""
a an the and or but if of to in on at by
for with from as is are was were be been
do did does have has had will would can
could should may might must you your we
our they their it its this that these
those what which who whom how why when
where there here so not no yes just about
mr senator chairman please sir thank
thanks i me my question
""".split())

YESNO_START = re.compile(
    r"^(do|does|did|is|are|was|were|will|"
    r"would|can|could|have|has|had|should|"
    r"shall)\b", re.I
)
DIRECT = re.compile(
    r"\b(yes|no|yeah|nope|correct|"
    r"that's right|that is right|"
    r"i do|i did|we do|we did|"
    r"we don't|we do not|"
    r"i don't(?! know| remember)|"
    r"i do not(?! know| remember)|"
    r"we have|we haven't|we have not)\b",
    re.I,
)

WORD = re.compile(r"[a-zA-Z']+")


def words(text):
    return WORD.findall(text.lower())


def count_phrases(text, phrases):
    low = text.lower()
    return sum(low.count(p) for p in phrases)


def per100(n, total):
    return round(100 * n / max(total, 1), 1)


def content(text):
    return {w for w in words(text)
            if w not in STOP and len(w) > 3}


def overlap(q, a):
    qs, as_ = content(q), content(a)
    if not qs:
        return None
    return round(len(qs & as_) / len(qs), 2)


def last_question(q):
    parts = re.split(r"(?<=[?])\s+", q)
    qs = [p for p in parts if p.endswith("?")]
    if qs:
        return qs[-1]
    return parts[-1]


def is_yes_no(q):
    if "yes or no" in q.lower():
        return True
    lq = last_question(q).strip()
    lq = re.sub(r"^(mr\. \w+,|so,|and,)\s*",
                "", lq, flags=re.I)
    return bool(YESNO_START.match(lq))


def gave_direct(a):
    first = " ".join(words(a)[:15])
    return bool(DIRECT.search(first))


def details(text):
    nums = len(re.findall(r"\d[\d,.]*", text))
    caps = 0
    for s in re.split(r"[.?!]\s+", text):
        toks = s.split()
        for t in toks[1:]:
            if t[:1].isupper() and t != "I":
                caps += 1
    return nums + caps


def score_pair(p):
    a = p["a"]
    w = words(a)
    n = len(w)
    yn = is_yes_no(p["q"])
    return {
        "n": p["n"],
        "asker": p["asker"],
        "words": n,
        "hedge": per100(
            count_phrases(a, HEDGES), n),
        "honesty": count_phrases(a, HONESTY),
        "self": per100(
            sum(1 for x in w if x in SELF), n),
        "detail": per100(details(a), n),
        "deflect": count_phrases(a, DEFLECT),
        "overlap": overlap(p["q"], a),
        "yes_no_q": yn,
        "direct": gave_direct(a) if yn
        else None,
    }


def add_baseline(rows):
    keys = ["hedge", "self", "detail"]
    base = {}
    for k in keys:
        vals = [r[k] for r in rows
                if r["words"] >= 20]
        base[k] = median(vals) if vals else 0
    for r in rows:
        r["flags"] = flags(r, base)
    return base


def flags(r, base):
    f = []
    if r["yes_no_q"] and not r["direct"]:
        f.append("non_answer: no yes/no")
    if r["deflect"]:
        f.append("non_answer: deflects")
    ov = r["overlap"]
    if ov is not None and ov < 0.1:
        if r["words"] >= 15:
            f.append("non_answer: off-topic")
    if r["words"] < 20:
        return f
    b = base
    if r["hedge"] >= max(2 * b["hedge"], 1):
        f.append("low_conviction: hedging")
    if r["honesty"]:
        f.append("honesty_words")
    if b["self"] and r["self"] <= 0.5 * b["self"]:
        f.append("pronoun_drop")
    if b["detail"] and (
            r["detail"] <= 0.5 * b["detail"]):
        f.append("fewer_details")
    return f


def score_all(pairs):
    rows = [score_pair(p) for p in pairs]
    base = add_baseline(rows)
    return rows, base
