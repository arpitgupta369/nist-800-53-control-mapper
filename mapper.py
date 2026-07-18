#!/usr/bin/env python3
"""
NIST SP 800-53 Rev.5 Control Mapper & Crosswalk
==============================================

Search a representative subset of NIST SP 800-53 Rev.5 controls (families
AC, AU, IA, SC, SI), inspect a control's detail, and view or export the
crosswalk that maps each control to ISO/IEC 27001:2022 Annex A and NIST CSF 2.0.

Commands:
    search  <keyword>            search titles/descriptions (optionally --family)
    show    <control-id>         show one control's full detail
    crosswalk <control-id>       show the ISO 27001 + CSF 2.0 mapping for a control
    export  [--out FILE]         export the full crosswalk to CSV
    --demo                       run a sample search + a sample crosswalk

Standard library only.
"""

import argparse
import csv
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONTROLS_FILE = os.path.join(BASE_DIR, "controls_800_53.json")
DEFAULT_EXPORT = os.path.join(BASE_DIR, "crosswalk_export.csv")


def load_data():
    with open(CONTROLS_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh)


def find_control(data, control_id):
    cid = control_id.upper()
    for c in data["controls"]:
        if c["id"].upper() == cid:
            return c
    return None


def search(data, keyword, family=None):
    kw = keyword.lower()
    results = []
    for c in data["controls"]:
        if family and c["family"].upper() != family.upper():
            continue
        haystack = f"{c['id']} {c['title']} {c['description']}".lower()
        if kw in haystack:
            results.append(c)
    return results


def print_control(data, c):
    fam_name = data["families"].get(c["family"], c["family"])
    print(f"\n{c['id']}  {c['title']}")
    print(f"  Family      : {c['family']} - {fam_name}")
    print(f"  Description : {c['description']}")
    print(f"  ISO 27001   : {', '.join(c['iso27001'])}")
    print(f"  CSF 2.0     : {', '.join(c['csf'])}")


def print_crosswalk(data, c):
    print(f"\nCrosswalk for {c['id']} - {c['title']}")
    print("-" * 56)
    print(f"  NIST 800-53 Rev5 : {c['id']} ({c['family']})")
    print(f"  ISO 27001:2022   : {', '.join(c['iso27001'])}")
    print(f"  NIST CSF 2.0     : {', '.join(c['csf'])}")
    print("-" * 56)


def export_csv(data, out_path):
    rows = []
    for c in data["controls"]:
        rows.append({
            "control_id": c["id"],
            "family": c["family"],
            "title": c["title"],
            "iso27001_2022": "; ".join(c["iso27001"]),
            "nist_csf_2_0": "; ".join(c["csf"]),
        })
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["control_id", "family", "title",
                            "iso27001_2022", "nist_csf_2_0"])
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def run_demo():
    data = load_data()
    print("=" * 60)
    print(" NIST 800-53 CONTROL MAPPER - DEMO")
    print("=" * 60)

    print("\n>> search 'crypt'")
    results = search(data, "crypt")
    for c in results:
        print(f"  {c['id']:<7} {c['title']}")

    print("\n>> search 'log' --family AU")
    for c in search(data, "log", family="AU"):
        print(f"  {c['id']:<7} {c['title']}")

    print("\n>> crosswalk SC-8")
    print_crosswalk(data, find_control(data, "SC-8"))

    print("\n>> export full crosswalk")
    n = export_csv(data, DEFAULT_EXPORT)
    print(f"  Wrote {n} rows to {os.path.basename(DEFAULT_EXPORT)}")
    print("\nDemo complete.")


def build_parser():
    p = argparse.ArgumentParser(
        description="NIST SP 800-53 Rev.5 control mapper and crosswalk.")
    p.add_argument("--demo", action="store_true", help="Run a sample search + crosswalk.")
    sub = p.add_subparsers(dest="command")

    s = sub.add_parser("search", help="Search controls by keyword")
    s.add_argument("keyword")
    s.add_argument("--family", help="Restrict to a family (AC/AU/IA/SC/SI)")

    sh = sub.add_parser("show", help="Show a control's detail")
    sh.add_argument("control_id")

    cw = sub.add_parser("crosswalk", help="Show a control's crosswalk")
    cw.add_argument("control_id")

    ex = sub.add_parser("export", help="Export the full crosswalk to CSV")
    ex.add_argument("--out", default=DEFAULT_EXPORT)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    data = load_data()

    if args.demo:
        run_demo()
        return 0

    if args.command == "search":
        results = search(data, args.keyword, args.family)
        if not results:
            print("No matching controls.")
            return 0
        print(f"{len(results)} control(s) match '{args.keyword}'"
              + (f" in family {args.family.upper()}" if args.family else "") + ":")
        for c in results:
            print(f"  {c['id']:<7} [{c['family']}] {c['title']}")

    elif args.command == "show":
        c = find_control(data, args.control_id)
        if not c:
            print(f"Control '{args.control_id}' not found.", file=sys.stderr)
            return 1
        print_control(data, c)

    elif args.command == "crosswalk":
        c = find_control(data, args.control_id)
        if not c:
            print(f"Control '{args.control_id}' not found.", file=sys.stderr)
            return 1
        print_crosswalk(data, c)

    elif args.command == "export":
        n = export_csv(data, args.out)
        print(f"Exported {n} controls to {args.out}")

    else:
        build_parser().print_help()

    return 0


if __name__ == "__main__":
    sys.exit(main())
