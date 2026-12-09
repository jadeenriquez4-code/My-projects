import argparse
import csv
import io
import re
from collections import Counter
from datetime import date
from pathlib import Path

REPORT_FIELDS = ("row", "field", "issue", "suggested_fix")
REQUIRED_FIELDS = {"staff_id", "display_name", "start_date"}


def valid_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_roster(source):
    reader = csv.reader(source, strict=True)
    headers = next(reader, [])
    if not REQUIRED_FIELDS.issubset(headers) or len(headers) != len(set(headers)):
        raise ValueError("Use unique column names including staff_id, display_name and start_date.")

    rows = []
    issues = []
    while True:
        line = reader.line_num + 1
        record = next(reader, None)
        if record is None:
            break
        if not record:
            continue
        if len(record) != len(headers):
            issues.append((line, "row", "Wrong column count", "Match the CSV header's column count."))
            continue
        rows.append((line, dict(zip(headers, record))))

    staff_ids = Counter(record["staff_id"].strip().casefold() for _, record in rows)
    for line, record in rows:
        staff_id = record["staff_id"].strip().casefold()
        if not staff_id:
            issues.append((line, "staff_id", "Missing staff ID",
                           "Enter the ID from the source roster."))
        elif staff_ids[staff_id] > 1:
            issues.append((line, "staff_id", "Duplicate staff ID",
                           "Confirm the source ID or remove the repeated record."))
        if not valid_date(record["start_date"].strip()):
            issues.append((line, "start_date", "Invalid start date",
                           "Confirm the date in the source roster and use YYYY-MM-DD."))
    return [dict(zip(REPORT_FIELDS, issue)) for issue in sorted(issues)]


def report_csv(issues):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=REPORT_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(issues)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description="Check a clinic staff roster before import.")
    parser.add_argument("roster", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.roster.resolve() == args.report.resolve():
        parser.error("Choose a report path different from the input roster.")
    try:
        with args.roster.open(encoding="utf-8-sig", newline="") as source:
            issues = check_roster(source)
        with args.report.open("w", encoding="utf-8", newline="") as target:
            target.write(report_csv(issues))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Could not check roster: {error}\n")
    print(f"{len(issues)} issue(s). Report written to {args.report}")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
