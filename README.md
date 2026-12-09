# Jade Enriquez · Health tech implementation portfolio

I’m targeting technical customer success and implementation roles in Canadian health tech. These portfolio demos draw on my background in telecommunications engineering, data analysis, clinician onboarding, and bilingual English/French support.

The demos follow **Cedar Bridge Notes**, a fictional clinical documentation rollout. Canal Clinic validates its staff roster before import, the onboarding team monitors first-note adoption across three clinics, and support reviews tickets in English and Québec French. All clinics, software, records, and tickets in the demos are fictional.

| Demo | What to try | Interview focus |
| --- | --- | --- |
| [Clinic adoption dashboard](clinic-adoption/) | Filter to Canal Clinic and compare closed and open seven-day windows | Explain the denominator and pick a follow-up |
| [CSV migration checker](migration-checker/) | Download the error report and recheck the corrected roster | Turn pre-import failures into row-level fixes |
| [Bilingual support triage](support-triage/) | Switch from English to a Québec French ticket and edit the draft | Explain the priority rule and exercise agent judgment |
| [Mental health intake drafts](mental-health-ai/) | Compare a policy-grounded draft with a case routed to staff | Explain local generation, citations, and human review |
| [Clinic access review](security-access-review/) | Compare account grants before and after simulated corrections | Discuss least privilege and offboarding |
| [Clinic go-live readiness](go-live-readiness/) | Resolve required evidence and export a handoff | Explain a go/no-go recommendation and its prerequisites |

## Run the portfolio

From the repository root with Python 3.12:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run portfolio_home.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open the local URL printed in the terminal and choose a demo from the sidebar. The apps run locally with bundled fictional data and require no accounts or API keys. Mental health intake drafts can also generate replies through an optional local Ollama model. Each demo has a standalone command and a screenshot in its folder.

## Verify

```sh
python -m unittest discover -s tests -v
```

The tests cover the adoption snapshot and day-seven boundary, CSV checks and report rows, all six bilingual sample tickets, the local model request contract, and access policy findings. See each demo for its expected results and interview walkthrough.
