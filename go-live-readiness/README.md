# Clinic go-live readiness

Use fictional launch evidence to rehearse a go/no-go conversation for Canal Clinic. Five checks are required and one is optional. Clinic lead approval waits on four prerequisite checks, even if approval evidence was entered early.

![Running demo showing the hold recommendation and launch blockers](screenshot.png)

## Run locally

Install the [portfolio dependencies](../README.md#run-the-portfolio), then run this from the repository root.

```sh
python -m streamlit run go-live-readiness/app.py
```

## Interview walkthrough

1. Start with **Hold** and three open required checks. Ask the clinic administrator for access-review evidence and the implementation lead for rollback evidence.
2. Enter fictional evidence for both. The approval row now asks for evidence. Add fictional clinic lead approval to see **Ready for sign-off**, even with office hours unscheduled.
3. Download the handoff CSV. Explain how the result changes if a prerequisite loses its evidence. The recommendation supports a human decision and the demo stores edits only for the current session.
