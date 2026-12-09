# Clinic access review

This defensive portfolio demo compares fictional staff account grants with a documented role policy before a clinic goes live. It also shows how to inspect access after offboarding.

![Running access review showing four findings across three accounts](screenshot.png)

## Run locally

Follow the [root setup](../README.md#run-the-portfolio) and run:

```sh
python -m streamlit run security-access-review/app.py
```

## Interview walkthrough

1. Open the role policy and explain why support can read the schedule while clinical note access belongs to clinical roles.
2. Show the four findings across three accounts. One support account has a clinical grant, an inactive clinician retains two grants, and an unrecognized role retains schedule access.
3. Download the findings for the access owner and switch to the simulated corrected snapshot. It shows zero out-of-policy grants. Both snapshots are local fixtures and the tool changes no live permissions.
