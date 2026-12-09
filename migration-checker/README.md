# CSV migration checker

Check a fictional Canal Clinic roster before importing it into Cedar Bridge Notes. The browser app and Python CLI share the same validator.

![Running migration checker showing five row-level findings and the CSV download button](screenshot.png)

## Run locally

Set up the [root environment](../README.md#run-the-portfolio), then run the app from the repository root.

```sh
python -m streamlit run migration-checker/app.py
```

The CLI needs only Python 3.12 and the standard library. Run each command separately from the repository root.

```sh
python migration-checker/check_roster.py migration-checker/sample_errors.csv --report errors.csv
python migration-checker/check_roster.py migration-checker/sample_corrected.csv --report corrected-report.csv
```

Exit codes are `0` when the checks pass, `1` when the report contains issues, and `2` when processing fails.

## Interview walkthrough

1. Open [Sample with errors](sample_errors.csv) in the app. The checker finds five issues across four rows. It flags both occurrences of a duplicate, a missing ID, an impossible date, and a date in an ambiguous format.
2. Click **Download CSV report**, then point to rows 2 and 5 for the duplicate and row 4 for the invalid date. Explain that I’d verify IDs and dates against the source roster before correcting them. [Example downloadable report](sample_report.csv)
3. Select **Corrected sample** and show the zero-issue result. The sample fixes are based on the fictional source roster. [Corrected example](sample_corrected.csv)

The checker expects UTF-8 CSV with `staff_id`, `display_name`, and `start_date` headers. It trims IDs and ignores case for duplicate detection. Start dates must be real calendar dates in `YYYY-MM-DD` format. Report rows refer to the physical line where each record starts, with the header on line 1.
