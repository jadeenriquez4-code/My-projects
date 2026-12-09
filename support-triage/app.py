import json
from pathlib import Path

import streamlit as st

from triage import suggest

st.set_page_config(page_title="Bilingual support triage", layout="wide")
st.caption("CEDAR BRIDGE NOTES  /  ENGLISH + FRANÇAIS QUÉBÉCOIS")
st.title("Bilingual support triage")
st.write("Review a fictional ticket and edit the suggested reply before sending it through your support channel.")

tickets = json.loads(Path(__file__).with_name("tickets.json").read_text(encoding="utf-8"))
choice = st.selectbox("Sample ticket", [ticket["title"] for ticket in tickets])
ticket = next(ticket for ticket in tickets if ticket["title"] == choice)
language = st.radio("Customer language", ["English", "Français (Québec)"],
                    index=int(ticket["locale"] == "fr"), horizontal=True, key=f"language-{choice}")
locale = "fr" if language.startswith("Français") else "en"

incoming, review = st.columns(2, gap="large")
with incoming:
    st.subheader("Customer message")
    st.write(ticket["message"])
    with st.expander("How the rules work"):
        st.write("The app matches whole words or phrases after ignoring case, accents and punctuation. "
                 "Category order is import, login, onboarding, then manual review. "
                 "A team-wide or blocked-import phrase raises priority. "
                 "The selected customer language sets the reply template.")
category, priority, template, category_match, impact_match = suggest(ticket["message"], locale)
with review:
    st.subheader("Agent review")
    category_card, priority_card = st.columns(2)
    category_card.metric("Category", category)
    priority_card.metric("Priority", priority)
    st.caption(f"Category rule: {category_match or 'manual review'} · "
               f"Priority rule: {impact_match or 'default'}")
    st.text_area("Editable reply draft", value=template, height=210, key=f"draft-{choice}-{locale}")
