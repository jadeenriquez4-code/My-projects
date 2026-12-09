import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
for project in ("clinic-adoption", "migration-checker", "support-triage"):
    path = str(ROOT / project)
    if path not in sys.path:
        sys.path.insert(0, path)

st.set_page_config(page_title="Jade Enriquez | Clinic rollout portfolio", layout="wide")
st.sidebar.title("Jade Enriquez")
st.sidebar.caption("Health tech implementation portfolio")
st.navigation([
    st.Page("clinic-adoption/app.py", title="Clinic adoption", default=True),
    st.Page("migration-checker/app.py", title="Migration checker", url_path="migration"),
    st.Page("support-triage/app.py", title="Bilingual support", url_path="support"),
]).run()
