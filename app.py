# app.py
# Step 1: shows the rulebook.
# Face, voice and text scoring come next.

import streamlit as st
from rulebook import RULES, SOURCES

st.set_page_config(
    page_title="Evasion Analyzer",
    layout="wide",
)

st.title("Evasion Analyzer")
st.caption(
    "Tests what lie-detector manuals "
    "claim against what research shows. "
    "This app never labels anything a lie."
)

levels = [
    "none", "weak", "mixed",
    "moderate", "fact",
]
pick = st.multiselect(
    "Evidence level",
    levels,
    default=levels,
)
only_use = st.checkbox(
    "Only cues we can measure on TV video"
)

rows = []
for r in RULES:
    if r["evidence"] not in pick:
        continue
    if only_use and not r["measurable"]:
        continue
    rows.append({
        "cue": r["id"],
        "channel": r["channel"],
        "manual claim": r["claim"],
        "evidence": r["evidence"],
        "note": r["note"],
        "source": r["source"],
        "checked": r["checked"],
    })

st.write(f"{len(rows)} of {len(RULES)} cues")
st.dataframe(
    rows,
    width="stretch",
    hide_index=True,
)

st.subheader("Score so far")
counts = {}
for r in RULES:
    e = r["evidence"]
    counts[e] = counts.get(e, 0) + 1
st.bar_chart(counts)

with st.expander("Sources"):
    for key, text in SOURCES.items():
        st.markdown(f"**{key}**: {text}")
