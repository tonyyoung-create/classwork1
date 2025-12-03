#!/usr/bin/env python3
"""
Download JSON from a CWA open data URL and extract temperature values.

Usage:
  python scrape_temperature.py --url <API_URL> [--output temps.csv]

This script is flexible: it recursively searches JSON for keys containing
keywords like 'temp', 'temperature', '溫度', or '氣溫' and extracts numeric values.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Tuple

import requests

DEFAULT_URL = (
    "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi/F-A0010-001"
    "?Authorization=CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F&downloadType=WEB&format=JSON"
)

KEYWORD_RE = re.compile(r"temp|temperature|溫度|氣溫", flags=re.IGNORECASE)


def is_number(value: Any) -> bool:
    try:
        float(value)
        return True
    except Exception:
        return False


def find_temperatures(obj: Any, path: str = "") -> List[Tuple[str, str]]:
    """Recursively search obj for keys that look like temperature and return (path, value).

    path: dotted path / indices like root.items[0].TEMP
    """
    results: List[Tuple[str, str]] = []

    if isinstance(obj, dict):
        for k, v in obj.items():
            cur_path = f"{path}.{k}" if path else k
            # If key name matches our temperature keywords and value looks numeric, record it
            if KEYWORD_RE.search(str(k)) and (is_number(v) or (isinstance(v, str) and is_number(v))):
                results.append((cur_path, str(v)))
            # If value is a primitive and the key doesn't match, still allow detection if the value's key contains temp-like text
            elif isinstance(v, (dict, list)):
                results.extend(find_temperatures(v, cur_path))
            else:
                # if the value is a string that contains a numeric temp with '°' or C/F, try to extract number
                if isinstance(v, str):
                    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:°|deg|c|C|f|F)?", v)
                    if m and KEYWORD_RE.search(k):
                        results.append((cur_path, m.group(1)))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            cur_path = f"{path}[{i}]"
            results.extend(find_temperatures(item, cur_path))

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract temperature values from CWA JSON")
    parser.add_argument("--url", default=DEFAULT_URL, help="CWA API URL to fetch JSON from")
    parser.add_argument("--file", help="Path to a local JSON file to parse instead of fetching from the network")
    parser.add_argument("--insecure", action="store_true", help="Disable SSL verification when fetching (useful for testing)")
    parser.add_argument("--output", help="CSV file to save extracted temperatures (path,value)")
    parser.add_argument("--limit", type=int, default=200, help="Maximum number of matches to print")
    args = parser.parse_args()

    data = None
    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Failed to read local JSON file: {e}", file=sys.stderr)
            return 2
    else:
        try:
            resp = requests.get(args.url, timeout=15, verify=not args.insecure)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Error fetching URL: {e}", file=sys.stderr)
            return 3

        try:
            data = resp.json()
        except json.JSONDecodeError as e:
            print(f"Response is not valid JSON: {e}", file=sys.stderr)
            return 4

    temps = find_temperatures(data)

    if not temps:
        print("No temperature-like keys/values were found in the JSON.\n" "This script searches for keys containing 'temp', 'temperature', '溫度', or '氣溫'.")
        return 0

    # Print a sample
    print(f"Found {len(temps)} temperature-like items. Showing up to {args.limit}:\n")
    for i, (p, v) in enumerate(temps[: args.limit], start=1):
        print(f"{i:3d}. {p} -> {v}")

    if args.output:
        try:
            import csv

            with open(args.output, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["path", "value"])
                for p, v in temps:
                    writer.writerow([p, v])
            print(f"\nSaved {len(temps)} items to {args.output}")
        except Exception as e:
            print(f"Failed to write output file: {e}", file=sys.stderr)
            return 4

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
