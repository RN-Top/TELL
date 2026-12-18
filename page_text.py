# page_text.py
# Tab 2: score a transcript's answers.

import streamlit as st

import transcript as tr
import textscore as ts


@st.cache_data(show_spinner=False)
def get_2018():
    return tr.fetch(tr.HEARING_2018)


def pick_source():
    how = st.radio(
        "Transcript",
        ["2018 Zuckerberg hearing",
         "Paste text", "Upload file"],
        horizontal=True,
    )
    if how.startswith("2018"):
        try:
            with st.spinner("Loading..."):
                return get_2018()
        except Exception as e:
            st.error(f"Couldn't load: {e}")
            return ""
    if how == "Paste text":
        return st.text_area(
            "One turn per line, like "
            "NAME: words", height=200)
    up = st.file_uploader(
        "Text or HTML file",
        type=["txt", "htm", "html"])
    if up:
        return up.read().decode(
            "utf-8", "ignore")
    return ""


def show():
    raw = pick_source()
    if not raw.strip():
        st.info("Load or paste a transcript.")
        return

    turns = tr.load(raw)
    if not turns:
        st.warning("No speaker turns found.")
        return
    names = [s for s, _ in tr.speakers(turns)]
    guess = 0
    for i, s in enumerate(names):
        if "zuckerberg" in s.lower():
            guess = i
    who = st.selectbox("Whose answers?",
                       names, index=guess)

    pairs = tr.pair_qa(turns, who)
    if not pairs:
        st.warning("No question/answer pairs.")
        return
    rows, base = ts.score_all(pairs)
    show_summary(rows, base)
    show_table(rows)
    show_one(pairs, rows)


def show_summary(rows, base):
    n = len(rows)
    yn = [r for r in rows if r["yes_no_q"]]
    nd = [r for r in yn if not r["direct"]]
    dodge = [r for r in rows if any(
        f.startswith("non_answer")
        for f in r["flags"])]
    c1, c2, c3 = st.columns(3)
    c1.metric("Answers", n)
    c2.metric("Yes/no Qs, no yes/no",
              f"{len(nd)} of {len(yn)}")
    c3.metric("Any dodge flag",
              f"{len(dodge)} of {n}")
    st.caption(
        "Baseline (his own median): "
        f"hedges {base['hedge']}/100 words, "
        f"'I' words {base['self']}/100, "
        f"details {base['detail']}/100. "
        "Flags mean a change from his own "
        "normal, not a lie."
    )


def show_table(rows):
    only = st.checkbox("Only flagged answers")
    view = []
    for r in rows:
        if only and not r["flags"]:
            continue
        v = dict(r)
        v["flags"] = ", ".join(r["flags"])
        view.append(v)
    st.dataframe(view, width="stretch",
                 hide_index=True)


def show_one(pairs, rows):
    st.subheader("Read one exchange")
    n = st.number_input(
        "Answer #", 1, len(pairs), 1)
    p = pairs[n - 1]
    r = rows[n - 1]
    st.markdown(f"**{p['asker']}:** {p['q']}")
    st.markdown(f"**Answer:** {p['a']}")
    if r["flags"]:
        st.warning(" | ".join(r["flags"]))
    else:
        st.success("No flags on this answer.")
