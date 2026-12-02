"""Read finalized OHLC bars from CSV and write a decision per row."""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys

from .detector import Bar, Detector, Settings


INPUT_FIELDS = ("timestamp", "open", "high", "low", "close")
OUTPUT_FIELDS = ("timestamp", "reference_ma", "trend_sma", "atr", "signal", "decision_code", "decision")


def scan(source, output, settings):
    reader = csv.DictReader(source, strict=True)
    names = reader.fieldnames or []
    if not set(INPUT_FIELDS).issubset(names) or len(names) != len(set(names)):
        raise ValueError("expected unique columns including " + ", ".join(INPUT_FIELDS))
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(OUTPUT_FIELDS)
    detector = Detector(settings)
    previous = None
    for row in reader:
        try:
            if None in row or None in row.values():
                raise ValueError("row does not match the header")
            timestamp = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            if timestamp.utcoffset() is None:
                raise ValueError("timestamp needs an explicit timezone")
            timestamp = timestamp.astimezone(timezone.utc)
            if previous is not None and timestamp <= previous:
                raise ValueError("timestamps must be strictly increasing")
            bar = Bar(*(float(row[field]) for field in INPUT_FIELDS[1:]))
            result = detector.add(bar)
        except (ValueError, ArithmeticError) as error:
            raise ValueError(f"CSV line {reader.line_num}: {error}") from error
        previous = timestamp
        writer.writerow((timestamp.isoformat(), result.reference, result.trend, result.atr,
                         int(result.signal), int(result.decision), result.decision.name))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="CSV file containing only finalized bars")
    parser.add_argument("--ma", choices=("SMA", "EMA"), default="SMA")
    parser.add_argument("--length", type=int, default=30)
    parser.add_argument("--trend-length", type=int, help="enable the trend SMA filter")
    parser.add_argument("--rising", action="store_true")
    parser.add_argument("--bullish", action="store_true")
    parser.add_argument("--atr-length", type=int, default=14)
    parser.add_argument("--max-atr", type=float, help="enable the ATR distance filter")
    args = parser.parse_args(argv)
    try:
        settings = Settings(args.ma, args.length, args.trend_length, args.rising,
                            args.bullish, args.atr_length, args.max_atr)
        with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
            scan(source, sys.stdout, settings)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
