# app.py
# Tell: what the manuals claim vs.
# what the evidence shows.

import streamlit as st

import page_face
import page_rules
import page_text

st.set_page_config(
    page_title="Tell",
    layout="wide",
)

st.title("Tell")
st.caption(
    "What the manuals claim vs. what "
    "the evidence shows. Tests "
    "lie-detector manual cues on "
    "real footage. "
    "This app never labels anything a lie."
)

tab1, tab2, tab3 = st.tabs(
    ["Face", "Transcript", "Rulebook"]
)
with tab1:
    page_face.show()
with tab2:
    page_text.show()
with tab3:
    page_rules.show()
