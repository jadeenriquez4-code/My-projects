# Clinic adoption dashboard

An onboarding specialist uses this Python, pandas, and Streamlit demo to decide where to follow up this week during the fictional Cedar Bridge Notes rollout.

![Running dashboard showing 4 of 7 closed windows completed on time and four open windows](screenshot.png)

## Run locally

Set up the [root environment](../README.md#run-the-portfolio), then run this from the repository root.

```sh
python -m streamlit run clinic-adoption/app.py
```

## Interview walkthrough

1. Start on December 8, 2026. Across three clinics, 4 of 7 clinicians with closed windows completed their first note on time (57%). Four windows are open, including one clinician who already completed a note.
2. Filter to Canal Clinic. I count each clinician once from their earliest invitation and use their first completed note on or after that date. A note completed on day seven counts. I use closed windows for the rate and show open windows with their own due dates and completion status.
3. Canal has three missed closed windows and an on-time rate of 1 of 4. I’d ask the clinic lead whether access or training is the blocker, offer a first-note walkthrough, and check back after the open windows close.
4. Switch to Harbour Clinic to show the undefined rate for zero closed windows. Move the snapshot date to December 11 to see how new windows close.

The data uses calendar dates and an end-of-day snapshot. The original invite determines clinic attribution. Later invites and repeat notes do not restart the clock. Notes completed after the snapshot are excluded. The queue ranks clinics by the number of missed closed windows.
