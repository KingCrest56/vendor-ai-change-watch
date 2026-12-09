"""Run the fictional year twice: once with owners acting on the watch, once with nobody acting,
and write the monthly executive reports for the year in which people acted."""
from __future__ import annotations

import calendar
import datetime as dt
from pathlib import Path

from .decisions import load_decisions
from .engine import findings, status
from .report import monthly
from .selftest import run as selftest

START, END = dt.date(2026, 11, 1), dt.date(2027, 10, 31)


def months(start=START, end=END):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield f"{y:04d}-{m:02d}", dt.date(y, m, calendar.monthrange(y, m)[1])
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def year(vendors, snaps, policy, owners, decisions) -> list[dict]:
    rows = []
    for month, as_of in months():
        items = status(findings(vendors, snaps, policy, as_of), decisions, vendors, owners, policy, as_of)
        rows.append({
            "month": month, "as_of": as_of, "items": items,
            "detected": len(items),
            "open": sum(1 for i in items if i.open),
            "past_due": sum(1 for i in items if i.state == "past_due"),
            "missed": sum(1 for i in items if i.objection_missed),
            "high_open": sum(1 for i in items if i.open and i.finding.severity == "high"),
        })
    return rows


def write(root: Path, vendors, snaps, policy, owners, out_md: Path, reports: Path | None) -> dict:
    acted, _ = load_decisions(root / "scenario" / "decisions")
    a = year(vendors, snaps, policy, owners, acted)
    b = year(vendors, snaps, policy, owners, {})
    lines = ["# A fictional year: acting on the watch versus leaving it alone", "",
             "Same 15 fictional vendors and the same year of vendor changes, Nov 2026 to Oct 2027. In one run the owners act on the "
             "weekly watch (decisions in `scenario/decisions/`, some of them late). In the other nobody acts. "
             "Numbers are at each month end. Fictional events: a stress test of the design, not operating evidence.", "",
             "| Month | Changes detected | Awaiting decision (acted on / left alone) | Past due (acted on / left alone) | "
             "Objection deadlines missed, total (acted on / left alone) |", "|---|---|---|---|---|"]
    for x, y in zip(a, b):
        lines.append(f"| {x['month']} | {x['detected']} | {x['open']} / {y['open']} | {x['past_due']} / {y['past_due']} | "
                     f"{x['missed']} / {y['missed']} |")
    last_a, last_b = a[-1], b[-1]
    summary = {
        "detected": last_a["detected"], "acted_open": last_a["open"], "left_open": last_b["open"],
        "acted_past_due": last_a["past_due"], "left_past_due": last_b["past_due"],
        "acted_missed": last_a["missed"], "left_missed": last_b["missed"],
        "left_high_open": last_b["high_open"],
    }
    lines += ["", "**What it shows**", "",
              f"- Left alone, all {summary['left_open']} changes are still undecided by October 2027, "
              f"{summary['left_high_open']} of them high severity, and every contractual right to object "
              f"({summary['left_missed']}) has lapsed unused.",
              f"- Acted on, {summary['acted_open']} remain open at year end and {summary['acted_missed']} objection "
              f"windows were still missed, both by late decisions. The watch cannot decide for people; it makes "
              f"lateness visible early enough to escalate.", ""]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if reports:
        reports.mkdir(parents=True, exist_ok=True)
        prev = None
        index = ["# Monthly vendor AI change reports (fictional year)", "",
                 "One page a month for the CEO and the executive committee, generated from the weekly watch "
                 "in the scenario where owners act. Fictional company, vendors and people.", "",
                 "| Month | Overall | Awaiting decision | Past due | Decisions asked of executives |", "|---|---|---|---|---|"]
        for row in a:
            text, k = monthly(row["month"], row["items"], prev, vendors, owners, snaps, row["as_of"],
                              selftest(vendors, snaps, policy, row["as_of"])[:2])
            (reports / f"monthly-{row['month']}.md").write_text(text, encoding="utf-8")
            overall = text.split("**Overall: ")[1].split("**")[0]
            asks = text.split("## Decisions needed from executives")[1].split("##")[0].strip()
            n_asks = 0 if asks.startswith("None") else asks.count("\n") + 1
            index.append(f"| [{row['month']}](monthly-{row['month']}.md) | {overall} | {row['open']} | "
                         f"{row['past_due']} | {n_asks} |")
            prev = k
        (reports / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    return summary
