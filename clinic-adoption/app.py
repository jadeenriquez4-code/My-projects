from pathlib import Path

import pandas as pd
import streamlit as st

from adoption import clinic_summary, clinician_outcomes

DATA = Path(__file__).parent
st.set_page_config(page_title="Clinic adoption", layout="wide")
st.caption("CEDAR BRIDGE NOTES  /  FICTIONAL ROLLOUT")
st.title("Clinic adoption dashboard")
st.write("Which clinic needs a follow-up this week?")

invites = pd.read_csv(DATA / "invites.csv", parse_dates=["invited_on"])
notes = pd.read_csv(DATA / "notes.csv", parse_dates=["completed_on"])
date_column, clinic_column = st.columns(2)
snapshot = date_column.date_input("As of (end of day)", pd.Timestamp("2026-12-08").date())
clinic = clinic_column.selectbox("Clinic", ["All clinics", *sorted(invites["clinic"].unique())])
outcomes = clinician_outcomes(invites, notes, pd.Timestamp(snapshot))
if clinic != "All clinics":
    outcomes = outcomes[outcomes["clinic"].eq(clinic)]
summary = clinic_summary(outcomes)
closed = int(summary["Closed"].sum())
on_time = int(summary["On time"].sum())
rate = f"{on_time / closed:.0%}" if closed else "—"

invited_card, adoption_card, open_card = st.columns(3)
invited_card.metric("Unique clinicians invited", len(outcomes))
adoption_card.metric("First note within seven days", rate)
adoption_card.caption(f"{on_time} of {closed} closed windows")
open_card.metric("Windows still open", int(summary["Open"].sum()))
open_card.caption(f"{outcomes.loc[outcomes['open'], 'on_time'].sum()} already completed a note")

st.subheader("Follow-up queue by clinic")
st.caption("Ranked by missed closed windows. The deadline includes day seven.")
table = summary.reset_index().rename(columns={"clinic": "Clinic"})
table["On-time rate"] = [
    f"{done / total:.0%} ({done}/{total})" if total else "— (0/0)"
    for done, total in zip(table["On time"], table["Closed"])
]
st.table(table.set_index("Clinic")[["On-time rate", "Missed", "Open", "Invited"]])

st.subheader("Clinicians with open windows")
open_windows = outcomes.loc[outcomes["open"], ["clinician_id", "clinic", "deadline", "on_time"]].copy()
open_windows.columns = ["Clinician", "Clinic", "Due by", "First note completed"]
open_windows["Due by"] = open_windows["Due by"].dt.date
if open_windows.empty:
    st.write("No open windows in this view.")
else:
    open_windows["First note completed"] = open_windows["First note completed"].map({True: "Yes", False: "No"})
    st.table(open_windows.set_index("Clinician"))

st.info("Dec 8 example: Start with Canal Clinic (1 of 4 on time). Ask its clinic lead about "
        "the three missed windows, confirm whether access or training is the blocker, "
        "and offer a first-note walkthrough. Keep open windows on the watch list.")
