import json
from pathlib import Path

import streamlit as st

from drafting import SOURCES, citation_matches, generate_local

st.set_page_config(page_title="Mental health intake drafts", layout="wide")
st.caption("CEDAR BRIDGE NOTES / FICTIONAL BEHAVIOURAL HEALTH INTAKE")
st.title("Mental health intake drafts")
st.write("Draft an administrative reply for staff review using a fictional clinic policy.")
cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
case = st.selectbox("Sample request", cases, format_func=lambda item: item["title"])
st.info(case["request"])

source = case["source"]
if source is None:
    st.warning("Route to the care team for human review. Drafting is disabled for this example.")
    st.stop()

st.subheader("Clinic policy")
st.write(f"**{source}** · {SOURCES[source]}")
mode = st.radio("Draft source", ["Saved example", "Local Ollama model"], horizontal=True)
key = f"generated-{source}"
if mode == "Local Ollama model":
    if st.button("Generate draft"):
        st.session_state.pop(key, None)
        try:
            with st.spinner("Generating locally…"):
                st.session_state[key] = generate_local(case)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            st.error("Could not generate a draft. Check that Ollama is running and the model is installed.")
    draft = st.session_state.get(key)
else:
    draft = case["draft"]

if draft is not None:
    edited = st.text_area("Review and edit draft", draft, height=150, key=f"draft-{source}-{mode}-{draft}")
    if citation_matches(edited, source):
        st.success("Citation matches the displayed policy.")
    else:
        st.warning("Add the displayed policy citation and remove any unknown policy citations.")
    st.caption("Read the draft against the policy before using it. The citation check verifies the ID only.")
