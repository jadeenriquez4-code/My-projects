import csv
import io
from pathlib import Path

import pandas as pd
import streamlit as st

from check_roster import check_roster, report_csv

DATA = Path(__file__).parent
st.set_page_config(page_title="CSV migration checker", layout="wide")
st.caption("CEDAR BRIDGE NOTES  /  CANAL CLINIC")
st.title("CSV migration checker")
st.write("Check a clinic’s staff roster before import.")

source = st.radio("Roster source", ["Sample with errors", "Corrected sample", "Upload CSV"], horizontal=True)
if source == "Upload CSV":
    upload = st.file_uploader("Fictional staff roster", type=["csv"])
    if upload is None:
        st.stop()
    raw = upload.getvalue()
else:
    name = "sample_errors.csv" if source == "Sample with errors" else "sample_corrected.csv"
    raw = (DATA / name).read_bytes()

try:
    issues = check_roster(io.StringIO(raw.decode("utf-8-sig"), newline=""))
except (ValueError, csv.Error) as error:
    st.error(f"Could not read the roster: {error}")
    st.stop()

if issues:
    affected = len({issue["row"] for issue in issues})
    st.markdown(f"**{len(issues)} issues across {affected} rows**")
    st.caption("Row numbers refer to the starting line in the source file, with the header on line 1.")
    st.table(pd.DataFrame(issues).rename(columns={
        "row": "CSV row", "field": "Field", "issue": "Issue", "suggested_fix": "Suggested fix"
    }).set_index("CSV row"))
else:
    st.success("0 issues found. The roster passed the demo checks.")
st.download_button("Download CSV report", report_csv(issues), "migration-report.csv", "text/csv")
