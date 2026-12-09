import pandas as pd


def clinician_outcomes(invites, notes, as_of):
    """Use the first invitation and the first observed post-invite note."""
    first_invites = (
        invites[invites["invited_on"].le(as_of)]
        .sort_values("invited_on", kind="stable")
        .drop_duplicates("clinician_id")
        .copy()
    )
    candidates = notes.merge(first_invites, on="clinician_id")
    observed = candidates[
        candidates["completed_on"].ge(candidates["invited_on"])
        & candidates["completed_on"].le(as_of)
    ]
    first_notes = observed.groupby("clinician_id")["completed_on"].min()
    first_invites["first_note_on"] = first_invites["clinician_id"].map(first_notes)
    first_invites["deadline"] = first_invites["invited_on"] + pd.Timedelta(days=7)
    first_invites["open"] = first_invites["deadline"].gt(as_of)
    first_invites["on_time"] = first_invites["first_note_on"].le(first_invites["deadline"])
    return first_invites


def clinic_summary(outcomes):
    closed = outcomes[~outcomes["open"]]
    summary = outcomes.groupby("clinic").agg(Invited=("clinician_id", "size"), Open=("open", "sum"))
    summary["Closed"] = closed.groupby("clinic").size().reindex(summary.index, fill_value=0)
    summary["On time"] = closed.groupby("clinic")["on_time"].sum().reindex(summary.index, fill_value=0)
    summary["Missed"] = summary["Closed"] - summary["On time"]
    return summary.sort_values("Missed", ascending=False, kind="stable")
