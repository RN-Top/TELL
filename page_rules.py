# page_rules.py
# Tab 1: the rulebook table.

import streamlit as st
from rulebook import RULES, SOURCES

LEVELS = [
    "none", "weak", "mixed",
    "moderate", "fact",
]


def show():
    pick = st.multiselect(
        "Evidence level",
        LEVELS,
        default=LEVELS,
    )
    only_use = st.checkbox(
        "Only cues we can measure on video"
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
    st.dataframe(rows, width="stretch",
                 hide_index=True)

    st.subheader("How the manuals score")
    counts = {}
    for r in RULES:
        e = r["evidence"]
        counts[e] = counts.get(e, 0) + 1
    st.bar_chart(counts)

    with st.expander("Sources"):
        for key, text in SOURCES.items():
            st.markdown(f"**{key}**: {text}")
