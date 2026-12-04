#!/usr/bin/env python3
"""Check a question paper (paper.json) against outcome-based education rules.

Usage: python3 check_paper.py paper.json
Exit code 0 = all rules pass, 1 = errors found. Prints a CO x Bloom's matrix of counted marks.
"""
import json
import sys
from collections import defaultdict

LEVELS = ["L1", "L2", "L3", "L4", "L5", "L6"]


def main(path: str) -> int:
    paper = json.load(open(path, encoding="utf-8"))
    qs, max_marks = paper["questions"], paper["max_marks"]
    errors = []

    nos = [q["no"] for q in qs]
    if len(nos) != len(set(nos)):
        errors.append("Question numbers are not unique.")

    # Count one option per or_group (the first one seen).
    counted, groups = [], defaultdict(list)
    for q in qs:
        if q.get("bloom") not in LEVELS:
            errors.append(f"Q{q['no']}: bloom must be one of {', '.join(LEVELS)}.")
            continue
        if not str(q.get("co", "")).startswith("CO"):
            errors.append(f"Q{q['no']}: missing co.")
            continue
        if q.get("or_group"):
            groups[q["or_group"]].append(q)
            if len(groups[q["or_group"]]) == 1:
                counted.append(q)
        else:
            counted.append(q)

    for g, opts in groups.items():
        if len(opts) != 2:
            errors.append(f"Choice group {g} must have exactly 2 options, has {len(opts)}.")
            continue
        a, b = opts
        if a["marks"] != b["marks"]:
            errors.append(f"Choice group {g}: options carry different marks.")
        if a["co"] != b["co"]:
            errors.append(f"Choice group {g}: options test different COs ({a['co']} vs {b['co']}).")
        if abs(LEVELS.index(a["bloom"]) - LEVELS.index(b["bloom"])) > 1:
            errors.append(f"Choice group {g}: Bloom's levels differ by more than one.")

    total = sum(q["marks"] for q in counted)
    if total != max_marks:
        errors.append(f"Total marks {total} do not equal max_marks {max_marks}.")

    for q in qs:
        if q["marks"] > 0.2 * max_marks:
            errors.append(f"Q{q['no']}: {q['marks']} marks is more than 20% of the paper.")
        if q.get("part") == "A" and q.get("bloom") not in ("L1", "L2"):
            errors.append(f"Q{q['no']}: Part A questions must be L1 or L2.")

    covered = {q["co"] for q in counted}
    missing = [c for c in paper.get("covers", []) if c not in covered]
    if missing:
        errors.append(f"COs not tested: {', '.join(missing)}.")

    higher = sum(q["marks"] for q in counted if LEVELS.index(q["bloom"]) >= 2)
    share = 100 * higher / total if total else 0
    if share < 40:
        errors.append(f"Only {share:.0f}% of marks are at L3 or above (need at least 40%).")

    # CO x Bloom's matrix of counted marks
    cos = sorted({q["co"] for q in counted} | set(paper.get("covers", [])))
    cell = defaultdict(int)
    for q in counted:
        cell[(q["co"], q["bloom"])] += q["marks"]
    print("| CO | " + " | ".join(LEVELS) + " | Total |")
    print("|---" * (len(LEVELS) + 2) + "|")
    for co in cos:
        row = [cell[(co, l)] or "" for l in LEVELS]
        print(f"| {co} | " + " | ".join(str(x) for x in row) + f" | {sum(cell[(co, l)] for l in LEVELS)} |")
    print(f"\nCounted marks: {total} / {max_marks}. Higher-order (L3+): {share:.0f}%.")

    if errors:
        print("\nERRORS:")
        for e in errors:
            print(" - " + e)
        return 1
    print("\nAll rules pass.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 check_paper.py paper.json")
    sys.exit(main(sys.argv[1]))
