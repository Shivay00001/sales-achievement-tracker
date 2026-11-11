#!/usr/bin/env python3
"""Sales Achievement Tracker — item #94.

Track achievement % vs target over months: per-month %,
best/worst month, average, trend, and an on-pace projection for
the current (in-progress) month. Pure arithmetic on the user's
own figures. Projection (only when days_elapsed and days_in_month
are given for the last month): projected = actual / days_elapsed
x days_in_month, assuming sales continue at the same daily rate —
labelled as an assumption, not a forecast.
"""
import datetime

MAX_MONTHS = 120


def _num(value, field, minimum=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError("%s must be a finite number" % field)
    if minimum is not None and n < minimum:
        raise ValueError("%s must be >= %s" % (field, minimum))
    return n


def _parse_month(value):
    if not isinstance(value, str):
        raise ValueError("month must be a YYYY-MM string")
    try:
        datetime.date.fromisoformat(value.strip() + "-01")
    except ValueError:
        raise ValueError("month must be a valid YYYY-MM string")
    return value.strip()


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    raw = payload.get("months", payload.get("entries", []))
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list) or not raw:
        raise ValueError("months must be a non-empty list of {month, target, actual}")
    if len(raw) > MAX_MONTHS:
        raise ValueError("too many months (max %d)" % MAX_MONTHS)
    months = []
    seen = set()
    for m in raw:
        if not isinstance(m, dict):
            raise ValueError("each month must be an object")
        month = _parse_month(m.get("month", ""))
        if month in seen:
            raise ValueError("duplicate month %s" % month)
        seen.add(month)
        target = _num(m.get("target"), "target for %s" % month, minimum=0)
        actual = _num(m.get("actual"), "actual for %s" % month, minimum=0)
        if target == 0:
            raise ValueError("target for %s must be > 0" % month)
        months.append({"month": month, "target": target, "actual": actual})
    months.sort(key=lambda m: m["month"])
    days_elapsed = payload.get("days_elapsed", payload.get("current_days_elapsed"))
    days_in_month = payload.get("days_in_month", payload.get("current_days_in_month"))
    pace = None
    if days_elapsed is not None or days_in_month is not None:
        if days_elapsed is None or days_in_month is None:
            raise ValueError("days_elapsed and days_in_month must be given together for an on-pace projection")
        de = _num(days_elapsed, "days_elapsed", minimum=1)
        dim = _num(days_in_month, "days_in_month", minimum=1)
        if de != int(de) or dim != int(dim):
            raise ValueError("days_elapsed and days_in_month must be whole numbers")
        if de > dim:
            raise ValueError("days_elapsed cannot exceed days_in_month")
        pace = {"days_elapsed": int(de), "days_in_month": int(dim)}
    return {"months": months, "pace": pace}


def build(inp):
    rows = []
    for m in inp["months"]:
        pct = round(m["actual"] / m["target"] * 100.0, 2)
        rows.append({"month": m["month"], "target": round(m["target"], 2),
                     "actual": round(m["actual"], 2), "pct_achieved": pct,
                     "gap": round(m["target"] - m["actual"], 2)})
    total_target = round(sum(r["target"] for r in rows), 2)
    total_actual = round(sum(r["actual"] for r in rows), 2)
    overall_pct = round(total_actual / total_target * 100.0, 2)
    avg_pct = round(sum(r["pct_achieved"] for r in rows) / len(rows), 2)
    best = max(rows, key=lambda r: r["pct_achieved"])
    worst = min(rows, key=lambda r: r["pct_achieved"])
    if len(rows) >= 2:
        first_half = rows[:len(rows) // 2]
        second_half = rows[len(rows) // 2:]
        avg_first = sum(r["pct_achieved"] for r in first_half) / len(first_half)
        avg_second = sum(r["pct_achieved"] for r in second_half) / len(second_half)
        diff = round(avg_second - avg_first, 2)
        trend = "Improving" if diff > 0 else ("Declining" if diff < 0 else "Flat")
    else:
        diff, trend = 0.0, "Not enough data (need 2+ months)"
    projection = None
    if inp["pace"] is not None:
        last = rows[-1]
        projected = round(last["actual"] / inp["pace"]["days_elapsed"] * inp["pace"]["days_in_month"], 2)
        proj_pct = round(projected / last["target"] * 100.0, 2)
        projection = {"month": last["month"], "days_elapsed": inp["pace"]["days_elapsed"],
                      "days_in_month": inp["pace"]["days_in_month"],
                      "projected_actual": projected, "projected_pct": proj_pct,
                      "projected_gap": round(last["target"] - projected, 2)}
    return {
        "title": "Sales achievement — %d month(s), %s%% overall, best %s, worst %s"
                 % (len(rows), _inr(overall_pct), best["month"], worst["month"]),
        "months": rows,
        "total_target": total_target,
        "total_actual": total_actual,
        "overall_pct": overall_pct,
        "average_pct": avg_pct,
        "best_month": best,
        "worst_month": worst,
        "trend": {"direction": trend, "change_pp": diff,
                  "note": "Second-half average % minus first-half average % (percentage points)."},
        "projection": projection,
        "summary": [
            "%d month(s): target Rs %s, actual Rs %s — %s%% overall (average %s%%/month)."
            % (len(rows), _inr(total_target), _inr(total_actual), _inr(overall_pct), _inr(avg_pct)),
            "Best month: %s (%s%%). Worst month: %s (%s%%)."
            % (best["month"], _inr(best["pct_achieved"]), worst["month"], _inr(worst["pct_achieved"])),
            "Trend: %s (%s pp)." % (trend, _inr(diff)),
        ],
        "footnotes": [
            "Achievement % = actual / target x 100 per month; overall % uses summed totals, average % is the mean of monthly %.",
            "On-pace projection (when given) assumes the current month continues at the same daily sales rate — an assumption, not a forecast.",
        ],
    }


def _inr(n):
    return "{:,.2f}".format(n)


def export_text(result, fmt):
    lines = []
    if fmt == "md":
        lines.append("# " + result["title"])
        lines.append("")
        lines.append("**Overall:** %s%% (target Rs %s, actual Rs %s)"
                     % (_inr(result["overall_pct"]), _inr(result["total_target"]), _inr(result["total_actual"])))
        lines.append("**Average/month:** %s%%" % _inr(result["average_pct"]))
        lines.append("**Best:** %s (%s%%) — **Worst:** %s (%s%%)"
                     % (result["best_month"]["month"], _inr(result["best_month"]["pct_achieved"]),
                        result["worst_month"]["month"], _inr(result["worst_month"]["pct_achieved"])))
        lines.append("**Trend:** %s (%s pp)" % (result["trend"]["direction"], _inr(result["trend"]["change_pp"])))
        if result["projection"]:
            p = result["projection"]
            lines.append("**On-pace projection (%s):** Rs %s (%s%% of target)"
                         % (p["month"], _inr(p["projected_actual"]), _inr(p["projected_pct"])))
        lines.append("")
        lines.append("## By month")
        for r in result["months"]:
            lines.append("- %s: target Rs %s, actual Rs %s, %s%%, gap Rs %s"
                         % (r["month"], _inr(r["target"]), _inr(r["actual"]),
                            _inr(r["pct_achieved"]), _inr(r["gap"])))
    else:
        lines.append(result["title"])
        lines.append("Overall: %s%%" % _inr(result["overall_pct"]))
        lines.append("Best: %s (%s%%) — Worst: %s (%s%%)"
                     % (result["best_month"]["month"], _inr(result["best_month"]["pct_achieved"]),
                        result["worst_month"]["month"], _inr(result["worst_month"]["pct_achieved"])))
        lines.append("Trend: %s (%s pp)" % (result["trend"]["direction"], _inr(result["trend"]["change_pp"])))
        lines.append("")
        for r in result["months"]:
            lines.append("%s: target Rs %s, actual Rs %s, %s%%, gap Rs %s"
                         % (r["month"], _inr(r["target"]), _inr(r["actual"]),
                            _inr(r["pct_achieved"]), _inr(r["gap"])))
    lines.append("")
    for f in result["footnotes"]:
        lines.append("- " + f)
    return "\n".join(lines) + "\n"
