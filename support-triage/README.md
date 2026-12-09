# Bilingual support triage

Review six fictional Cedar Bridge Notes support tickets covering login, onboarding, and data imports in English and Québec French.

![Running triage app showing a Québec French login ticket, matched rule, and editable French reply](screenshot.png)

## Run locally

Set up the [root environment](../README.md#run-the-portfolio), then run this from the repository root.

```sh
python -m streamlit run support-triage/app.py
```

## Interview walkthrough

1. Open the English team lockout ticket. The `login` phrase selects Login and `whole team` raises priority to High. I’d confirm scope and timing in the draft and ask for the exact error without passwords or codes.
2. Switch to **Clinique du Canal · Code de connexion**. The ticket gets **Connexion** and **Normale** because the message describes one affected account and no team-wide or blocked-import phrase matches. Edit the Québec French draft in place.
3. Open **How the rules work** and try an import ticket. Whole-word and phrase matches use a fixed order of import, login, then onboarding. The fallback is manual review. Priority uses an independent phrase list, and the customer's selected language determines the reply template.

Sample tickets carry an explicit language that the agent can override. Keyword rules can miss context such as negation, so the category, priority, and reply are suggestions for agent review. Drafts live in the current app session. The demo has no sending integration.
