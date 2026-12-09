def evaluate(checks, evidence):
    """Evaluate checks in dependency order and return each status and launch recommendation."""
    completed = set()
    results = []
    for item in checks:
        key = item["key"]
        waiting = [parent for parent in item.get("after", []) if parent not in completed]
        proof = evidence.get(key, "").strip()
        if waiting:
            status = "Waiting on prerequisites"
        elif not proof:
            status = "Evidence needed"
        else:
            status = "Complete"
            completed.add(key)
        results.append({
            "Check": item["check"],
            "Owner": item["owner"],
            "Required": item["required"],
            "Status": status,
            "Evidence": proof,
        })
    blockers = sum(row["Required"] and row["Status"] != "Complete" for row in results)
    return results, blockers
