import csv
import io
import json
from pathlib import Path

import streamlit as st

from readiness import evaluate

st.set_page_config(page_title="Clinic go-live readiness", layout="wide")
st.caption("CEDAR BRIDGE NOTES / CANAL CLINIC")
st.title("Clinic go-live readiness")
st.write("Review launch evidence, identify blockers, and prepare a handoff for the clinic lead.")

checks = json.loads(Path(__file__).with_name("checks.json").read_text(encoding="utf-8"))
evidence = {
    item["key"]: st.session_state.get(item["key"], item["evidence"])
    for item in checks
}
results, blockers = evaluate(checks, evidence)
decision, open_checks = st.columns(2)
decision.metric("Launch recommendation", "Hold" if blockers else "Ready for sign-off")
open_checks.metric("Open required checks", blockers)
st.table(results)

with st.expander("Update evidence"):
    for item in checks:
        st.text_input(item["check"], value=item["evidence"], key=item["key"],
                      help=f"Owner: {item['owner']}. Use fictional evidence only.")

report = io.StringIO()
writer = csv.DictWriter(report, fieldnames=list(results[0]))
writer.writeheader()
# Preserve evidence as text if the handoff is opened in a spreadsheet.
for row in results:
    line = dict(row)
    if line["Evidence"].startswith(("=", "+", "-", "@")):
        line["Evidence"] = "'" + line["Evidence"]
    writer.writerow(line)
st.download_button("Download handoff CSV", report.getvalue(), "go-live-handoff.csv", "text/csv")
