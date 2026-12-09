"""Read-only access policy review for the fictional rollout."""

POLICY = {
    "intake": {"schedule.read", "schedule.write"},
    "clinician": {"schedule.read", "notes.read", "notes.write"},
    "support": {"schedule.read"},
}


def review_access(records):
    findings = []
    for account in records:
        allowed = POLICY.get(account["role"], set()) if account["active"] else set()
        for grant in sorted(set(account["grants"]) - allowed):
            if not account["active"]:
                reason = "Inactive account retains access"
            elif account["role"] not in POLICY:
                reason = "Role is absent from the access policy"
            else:
                reason = "Grant falls outside role policy"
            findings.append({
                "Account": account["id"],
                "Role": account["role"],
                "Grant": grant,
                "Finding": reason,
                "Suggested action": "Confirm with the access owner and revoke if unauthorized.",
            })
    return findings
