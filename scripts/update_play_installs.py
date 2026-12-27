#!/usr/bin/env python3
"""Publish the number of Google Play installations.

The number is the sum of daily "Install events" over every monthly overview
report, so it includes reinstalls: it is not a count of users. It is recomputed
from the full history each time, never added to the stored value.
"""
import argparse
import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

PACKAGE = "com.flashtech.flash"
METRIC = "install_events"
# First day in Play's reports for this app. A total that starts later is partial.
FIRST_REPORT_DATE = date(2026, 3, 16)
MAX_SAFE_INTEGER = 2**53 - 1
# Play publishes 3-7 days late. Older than this means the export has stopped.
MAX_REPORT_AGE_DAYS = 14
REQUIRED_COLUMNS = ("date", "package name", "install events")
DIMENSION_COLUMNS = {
    "app version",
    "carrier",
    "country",
    "country code",
    "device",
    "device model",
    "device type",
    "form factor",
    "language",
    "os version",
    "android version",
}
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COUNT_PATTERN = re.compile(r"^(?:\d+|[1-9]\d{0,2}(?:,\d{3})+)$")


def read_days(source: Path, days: dict) -> None:
    with source.open("rb") as file:
        has_utf16_bom = file.read(2) in (b"\xff\xfe", b"\xfe\xff")

    encoding = "utf-16" if has_utf16_bom else "utf-8-sig"
    with source.open(encoding=encoding, newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames is None:
            raise ValueError(f"{source.name} has no CSV header")
        reader.fieldnames = [(name or "").strip().casefold() for name in reader.fieldnames]
        if set(REQUIRED_COLUMNS).difference(reader.fieldnames):
            raise ValueError(f"{source.name} is missing a required column")
        dimensions = DIMENSION_COLUMNS.intersection(reader.fieldnames)

        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{source.name} has a malformed row")
            if row["package name"].strip() != PACKAGE:
                continue
            if any(row[name].strip() for name in dimensions):
                raise ValueError("Expected an app-wide report; a breakdown dimension is populated")

            text = row["date"].strip()
            if not DATE_PATTERN.fullmatch(text):
                raise ValueError(f"{source.name} has an invalid date")
            day = date.fromisoformat(text)

            count = row["install events"].strip()
            if not COUNT_PATTERN.fullmatch(count):
                raise ValueError(f"Invalid Install events value on {text}")
            count = int(count.replace(",", ""))
            if days.setdefault(day, count) != count:
                raise ValueError(f"Reports disagree about {text}")


def parse_reports(sources: list, today: date) -> dict:
    days = {}
    for source in sources:
        read_days(source, days)
    if not days:
        raise ValueError(f"No install reports found for {PACKAGE}")

    first, latest = min(days), max(days)
    if first != FIRST_REPORT_DATE:
        raise ValueError(f"History must start on {FIRST_REPORT_DATE}, not {first}")
    missing = [
        first + timedelta(offset)
        for offset in range((latest - first).days)
        if first + timedelta(offset) not in days
    ]
    if missing:
        raise ValueError(f"{len(missing)} days are missing, first {missing[0]}")
    if latest > today:
        raise ValueError("A report is dated in the future")
    if (today - latest).days > MAX_REPORT_AGE_DAYS:
        raise ValueError(f"Newest report is {(today - latest).days} days old")

    total = sum(days.values())
    if not 0 < total <= MAX_SAFE_INTEGER:
        raise ValueError("Install events total is empty or out of range")
    return {"count": total, "reportDate": latest.isoformat(), "metric": METRIC}


def update_snapshot(sources: list, output: Path, today: date = None, allow_lower=False) -> bool:
    snapshot = parse_reports(sources, today or date.today())

    if output.exists():
        try:
            published = json.loads(output.read_text(encoding="utf-8"))
            published_date = date.fromisoformat(published["reportDate"])
            published_count = int(published["count"])
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            raise ValueError("Published install snapshot is invalid; refusing to replace it") from error

        if date.fromisoformat(snapshot["reportDate"]) < published_date:
            raise ValueError("Reports are older than the published snapshot")
        # Google can correct old days downward, but a person should look first.
        if (
            published.get("metric") == METRIC
            and snapshot["count"] < published_count
            and not allow_lower
        ):
            raise ValueError(
                f"Total {snapshot['count']} is lower than the published {published_count}"
            )
        if published == snapshot:
            return False

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f"{output.name}.tmp")
    try:
        temporary.write_text(json.dumps(snapshot) + "\n", encoding="utf-8")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", type=Path, nargs="+", help="All monthly overview CSV reports")
    parser.add_argument("--allow-lower", action="store_true", help="Accept a corrected, lower total")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "play-installs.json",
    )
    args = parser.parse_args()

    try:
        changed = update_snapshot(args.sources, args.output, allow_lower=args.allow_lower)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(f"Play install refresh rejected: {error}", file=sys.stderr)
        return 1

    print("Play install snapshot updated." if changed else "Play install snapshot unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
