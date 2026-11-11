#!/usr/bin/env python3
"""Sim tests for sales-achievement-tracker (no server, no LLM)."""
import sys

import achievement_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def main():
    months = [
        {"month": "2026-09", "target": 400000, "actual": 380000},   # 95%
        {"month": "2026-10", "target": 400000, "actual": 420000},   # 105%
        {"month": "2026-11", "target": 500000, "actual": 300000},   # 60%
    ]
    r = achievement_engine.build(achievement_engine.parse_inputs({"months": months}))
    check("a: overall 84.62", abs(r["overall_pct"] - 84.62) < 0.01, str(r["overall_pct"]))
    check("a: avg 86.67", abs(r["average_pct"] - 86.67) < 0.01, str(r["average_pct"]))
    check("a: best Oct 105", r["best_month"]["month"] == "2026-10"
          and r["best_month"]["pct_achieved"] == 105, str(r["best_month"]))
    check("a: worst Nov 60", r["worst_month"]["month"] == "2026-11"
          and r["worst_month"]["pct_achieved"] == 60, str(r["worst_month"]))
    check("a: totals", r["total_target"] == 1300000 and r["total_actual"] == 1100000)
    # trend: first half [95] avg 95, second half [105,60] avg 82.5 -> -12.5 Declining
    check("a: trend Declining -12.5", r["trend"]["direction"] == "Declining"
          and abs(r["trend"]["change_pp"] - (-12.5)) < 0.01, str(r["trend"]))
    check("a: no projection", r["projection"] is None)
    # (b) on-pace projection: Nov actual 300000 over 11/30 days -> 818181.82, 163.64%
    r = achievement_engine.build(achievement_engine.parse_inputs(
        {"months": months, "days_elapsed": 11, "days_in_month": 30}))
    p = r["projection"]
    check("b: projected 818181.82", abs(p["projected_actual"] - 818181.82) < 0.01, str(p))
    check("b: projected pct 163.64", abs(p["projected_pct"] - 163.64) < 0.01, str(p))
    # (c) single month: trend not enough data, best==worst
    r = achievement_engine.build(achievement_engine.parse_inputs(
        {"months": [months[0]]}))
    check("c: single month best==worst", r["best_month"]["month"] == r["worst_month"]["month"] == "2026-09")
    check("c: trend note", r["trend"]["direction"].startswith("Not enough data"))
    # (d) unsorted input is sorted by month
    r = achievement_engine.build(achievement_engine.parse_inputs(
        {"months": [months[2], months[0], months[1]]}))
    check("d: sorted", [m["month"] for m in r["months"]] == ["2026-09", "2026-10", "2026-11"])
    # validation
    for bad, why in [
            ({"months": []}, "empty"),
            ({"months": [{"month": "2026-09", "target": 0, "actual": 1}]}, "zero target"),
            ({"months": [{"month": "Sep 2026", "target": 1, "actual": 1}]}, "bad month format"),
            ({"months": [{"month": "2026-09", "target": 1, "actual": 1},
                        {"month": "2026-09", "target": 1, "actual": 1}]}, "duplicate month"),
            ({"months": [{"month": "2026-09", "target": 1, "actual": -1}]}, "negative actual"),
            ({"months": months, "days_elapsed": 11}, "pace half given"),
            ({"months": months, "days_elapsed": 31, "days_in_month": 30}, "elapsed > in-month"),
            ("not a dict", "non-dict"),
    ]:
        try:
            achievement_engine.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    # export renders
    r = achievement_engine.build(achievement_engine.parse_inputs({"months": months}))
    md = achievement_engine.export_text(r, "md")
    check("export md has best", "2026-10" in md and "105.00" in md, md[:200])
    txt = achievement_engine.export_text(r, "txt")
    check("export txt has worst", "2026-11" in txt)

    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
