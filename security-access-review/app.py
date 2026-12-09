import json
from pathlib import Path

import pandas as pd
import streamlit as st

from audit import POLICY, review_access

st.set_page_config(page_title="Clinic access review", layout="wide")
st.caption("CEDAR BRIDGE NOTES / DEFENSIVE SECURITY")
st.title("Clinic access review")
st.write("Compare fictional account permissions with the role policy before go-live.")
accounts = json.loads(Path(__file__).with_name("demo.json").read_text(encoding="utf-8"))
scenario = st.radio("Access snapshot", ["Before review", "After simulated corrections"], horizontal=True)
if scenario == "After simulated corrections":
    accounts = [
        dict(account, grants=sorted(set(account["grants"]) & POLICY.get(account["role"], set()))
             if account["active"] else [])
        for account in accounts
    ]

findings = review_access(accounts)
accounts_card, findings_card, impacted_card = st.columns(3)
accounts_card.metric("Accounts reviewed", len(accounts))
findings_card.metric("Grants to review", len(findings))
impacted_card.metric("Accounts with findings", len({finding["Account"] for finding in findings}))
with st.expander("Role policy"):
    st.table(pd.DataFrame(
        [{"Role": role, "Allowed grants": ", ".join(sorted(grants))} for role, grants in POLICY.items()]
    ).set_index("Role"))
    st.caption("Inactive accounts and roles outside the policy have no authorized grants.")

if findings:
    table = pd.DataFrame(findings).set_index("Account")
    st.table(table)
    st.download_button("Download findings", table.to_csv(), "access-review.csv", "text/csv")
else:
    st.success("No grants outside the demo policy in this snapshot.")
