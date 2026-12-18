# rulebook.py
# Deception "cues" from manuals, each rated
# against research evidence.
#
# evidence levels:
#  none     = research finds no real link
#  weak     = tiny or shaky link
#  mixed    = studies disagree
#  moderate = best-supported cues (still
#             not proof of lying)
#  fact     = measures something real
#             (like a dodge), not a lie
#
# checked = True means the source was
# confirmed against its official listing.

SOURCES = {
    "NAV01": (
        "Navarro & Schafer, 'Detecting "
        "Deception', FBI Law Enforcement "
        "Bulletin 70(7), July 2001, 9-13"
    ),
    "ADA96": (
        "Adams, 'Statement Analysis: What "
        "Do Suspects' Words Really "
        "Reveal?', FBI Law Enforcement "
        "Bulletin 65(10), Oct 1996, 12-20"
    ),
    "REID": (
        "Inbau, Reid, Buckley & Jayne, "
        "Criminal Interrogation and "
        "Confessions (Reid Technique)"
    ),
    "FM222": (
        "US Army Field Manual 2-22.3, "
        "Human Intelligence Collector "
        "Operations (2006)"
    ),
    "DEP03": (
        "DePaulo et al., 'Cues to "
        "Deception', Psychological "
        "Bulletin 129(1), 2003"
    ),
    "NRC03": (
        "National Research Council, The "
        "Polygraph and Lie Detection, 2003"
    ),
}

RULES = [
    # ---------- FACE / HEAD ----------
    {
        "id": "gaze_aversion",
        "channel": "face",
        "source": "NAV01",
        "claim": "Looks away on hard questions",
        "measure": "eye direction off-center",
        "evidence": "none",
        "note": "No link found in DEP03",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "head_mismatch",
        "channel": "face",
        "source": "NAV01",
        "claim": "Head moves against the words",
        "measure": "nod vs 'no' word timing",
        "evidence": "weak",
        "note": "Little direct testing",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "yawning",
        "channel": "face",
        "source": "NAV01",
        "claim": "Yawns under stress",
        "measure": "long wide mouth opening",
        "evidence": "none",
        "note": "Not supported in DEP03",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "blink_rate",
        "channel": "face",
        "source": "REID",
        "claim": "Blinks more when lying",
        "measure": "blinks per minute",
        "evidence": "none",
        "note": "No reliable link in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "posture_shift",
        "channel": "face",
        "source": "REID",
        "claim": "Shifts position on key Qs",
        "measure": "head position jumps",
        "evidence": "none",
        "note": "No link found in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "lip_press",
        "channel": "face",
        "source": "DEP03",
        "claim": "Presses lips together",
        "measure": "lip gap near zero",
        "evidence": "weak",
        "note": "Small effect in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "chin_raise",
        "channel": "face",
        "source": "DEP03",
        "claim": "Raises chin",
        "measure": "chin landmark lift",
        "evidence": "weak",
        "note": "Small effect in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "smiling",
        "channel": "face",
        "source": "REID",
        "claim": "Odd or nervous smiling",
        "measure": "mouth corner lift",
        "evidence": "none",
        "note": "Overall smiling: no link",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "pupil_size",
        "channel": "face",
        "source": "DEP03",
        "claim": "Pupils widen",
        "measure": "needs close-up eye video",
        "evidence": "moderate",
        "note": "Can't read on TV footage",
        "measurable": False,
        "checked": False,
    },
    # ---------- BODY ----------
    {
        "id": "fewer_gestures",
        "channel": "body",
        "source": "NAV01",
        "claim": "Stops using hand gestures",
        "measure": "hands often off camera",
        "evidence": "weak",
        "note": "Small drop in DEP03",
        "measurable": False,
        "checked": True,
    },
    {
        "id": "feet_point",
        "channel": "body",
        "source": "NAV01",
        "claim": "Feet fidget or point to door",
        "measure": "feet rarely on camera",
        "evidence": "none",
        "note": "Leg/foot moves: no link",
        "measurable": False,
        "checked": True,
    },
    # ---------- TIMING / VOICE ----------
    {
        "id": "slow_answer",
        "channel": "timing",
        "source": "REID",
        "claim": "Delays before answering",
        "measure": "gap: question end to reply",
        "evidence": "none",
        "note": "No link found in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "pitch_rise",
        "channel": "voice",
        "source": "DEP03",
        "claim": "Voice pitch goes up",
        "measure": "pitch vs own baseline",
        "evidence": "weak",
        "note": "Small effect in DEP03",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "polygraph_cqt",
        "channel": "body",
        "source": "NRC03",
        "claim": "Bigger body reaction on key Qs",
        "measure": "needs pulse/sweat sensors",
        "evidence": "mixed",
        "note": "Above chance, far from proof",
        "measurable": False,
        "checked": False,
    },
    # ---------- WORDS ----------
    {
        "id": "pronoun_drop",
        "channel": "text",
        "source": "ADA96",
        "claim": "Drops 'I' or shifts pronouns",
        "measure": "'I' rate vs own baseline",
        "evidence": "weak",
        "note": "Statement analysis: thin data",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "tense_shift",
        "channel": "text",
        "source": "ADA96",
        "claim": "Switches verb tense",
        "measure": "past/present switches",
        "evidence": "weak",
        "note": "Statement analysis: thin data",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "extra_info",
        "channel": "text",
        "source": "ADA96",
        "claim": "Adds unasked information",
        "measure": "off-topic share of answer",
        "evidence": "weak",
        "note": "Statement analysis: thin data",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "low_conviction",
        "channel": "text",
        "source": "ADA96",
        "claim": "Hedges: 'I think', 'I believe'",
        "measure": "hedge words per 100 words",
        "evidence": "weak",
        "note": "Hedging is also just caution",
        "measurable": True,
        "checked": True,
    },
    {
        "id": "honesty_words",
        "channel": "text",
        "source": "REID",
        "claim": "Says 'to be honest' etc.",
        "measure": "count of honesty phrases",
        "evidence": "weak",
        "note": "Often a plain speech habit",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "fewer_details",
        "channel": "text",
        "source": "DEP03",
        "claim": "Gives fewer specific details",
        "measure": "names/numbers/places count",
        "evidence": "moderate",
        "note": "Among best-supported cues",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "repeat_mismatch",
        "channel": "text",
        "source": "FM222",
        "claim": "Story changes on repeat Qs",
        "measure": "compare answers, same topic",
        "evidence": "mixed",
        "note": "Liars can be very consistent",
        "measurable": True,
        "checked": False,
    },
    {
        "id": "non_answer",
        "channel": "text",
        "source": "REID",
        "claim": "Doesn't answer the question",
        "measure": "answer vs question overlap",
        "evidence": "fact",
        "note": "Shows dodging, not lying",
        "measurable": True,
        "checked": False,
    },
]


def by_channel(channel):
    return [
        r for r in RULES
        if r["channel"] == channel
    ]


def usable():
    return [r for r in RULES if r["measurable"]]


def source_text(rule):
    return SOURCES[rule["source"]]
