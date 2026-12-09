"""Export the fictional year's monthly numbers as JSON for an executive dashboard.

Writes kris.json, risks.json, decisions.json and events.json to the folder given
(default: build/dashboard). Each file is {"rows": [...], "meta": [...]}; the meta carries this
script's own text so every number can be traced and re-run. Run from the repository root:
  python scripts/export_dashboard.py build/dashboard
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vendorwatch.decisions import load_decisions  # noqa: E402
from vendorwatch.model import load_all  # noqa: E402
from vendorwatch.report import exec_decisions, kris as kri_rows  # noqa: E402
from vendorwatch.rules import RULES  # noqa: E402
from vendorwatch.selftest import run as selftest  # noqa: E402
from vendorwatch.simulate import year  # noqa: E402

OUTCOME = {"accept": "accepted", "turn_off": "turned off", "renegotiate": "renegotiating",
           "object": "objected", "exit": "exiting"}


def main(out: Path) -> None:
    import datetime as dt
    policy, owners, vendors, snaps = load_all(ROOT)
    acted, _ = load_decisions(ROOT / "scenario" / "decisions")
    a = year(vendors, snaps, policy, owners, acted)
    b = year(vendors, snaps, policy, owners, {})
    kris, risks, decisions, events = [], [], [], []
    for x, y in zip(a, b):
        as_of = x["as_of"]
        start = dt.date.fromisoformat(x["month"] + "-01")
        items = x["items"]
        st = selftest(vendors, snaps, policy, as_of)[:2]
        k = {name: (val, status) for name, val, status, _ in kri_rows(items, vendors, snaps, as_of, start, st)}
        statuses = [s for _, s in k.values()]
        overall = "Action needed" if "Action needed" in statuses else ("Watch" if "Watch" in statuses else "On target")
        made = [i for i in items if i.first_decided and start <= i.first_decided <= as_of]
        days = [(i.first_decided - i.finding.detected).days for i in made]
        asks = exec_decisions(items, vendors, owners, snaps, as_of, start)
        kris.append({
            "month": x["month"], "as_of": as_of.isoformat(),
            "awaiting": x["open"], "awaiting_high": x["high_open"], "past_due": x["past_due"],
            "objections_missed_month": int(k["Objection deadlines missed this month"][0]),
            "objections_missed_total": x["missed"],
            "tier1_training_undecided": int(k["Tier 1 vendors that may train on our data, undecided"][0]),
            "median_days_to_decide": statistics.median(days) if days else None,
            "reopened": int(k["Decisions expired or reopened at renewal"][0]),
            "self_test_caught": st[0], "self_test_total": st[1],
            "detected_this_month": sum(1 for i in items if start <= i.finding.detected <= as_of),
            "decided_this_month": len(made), "decisions_needed": len(asks), "overall": overall,
            "left_alone_awaiting": y["open"], "left_alone_past_due": y["past_due"],
            "left_alone_objections_missed_total": y["missed"],
        })
        for i in sorted((i for i in items if i.open), key=lambda i: ({"high": 0, "medium": 1, "low": 2}[i.finding.severity], i.finding.due)):
            f = i.finding
            risks.append({"month": x["month"], "vendor": vendors[f.vendor].name, "change": f"{RULES[f.rule]} ({f.subject})",
                          "severity": f.severity, "decides": owners.roles[f.decide]["title"], "due": f.due.isoformat(),
                          "status": {"open": "Awaiting decision", "past_due": "Past due", "lapsed": "Decision expired"}[i.state]})
        for n, text in enumerate(asks, 1):
            decisions.append({"month": x["month"], "n": n, "decision": text})
        for i in sorted(items, key=lambda i: i.finding.detected):
            f = i.finding
            if start <= f.detected <= as_of:
                events.append({"month": x["month"], "date": f.detected.isoformat(),
                               "event": f"{vendors[f.vendor].name}: {RULES[f.rule][:1].lower() + RULES[f.rule][1:]} ({f.subject}), {f.severity}"})
        for i in items:
            f, d = i.finding, i.decision
            if d and i.state in ("decided", "lapsed") and start <= d.date <= as_of:
                again = " at contract renewal" if d.date != i.first_decided else ""
                events.append({"month": x["month"], "date": d.date.isoformat(),
                               "event": f"{owners.roles[f.decide]['title']} decided{again} on {vendors[f.vendor].name} ({f.subject}): {OUTCOME[d.outcome]}"})
    events.sort(key=lambda e: (e["month"], e["date"]))
    code = Path(__file__).read_text(encoding="utf-8")
    meta = [{"label": "export_dashboard.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Input", "value": "snapshots/ and scenario/decisions/: the fictional year, owners acting on the watch"},
            {"label": "Repository", "value": "github.com/KingCrest56/vendor-ai-change-watch"}]
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("kris", kris), ("risks", risks), ("decisions", decisions), ("events", events)):
        (out / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, indent=1), encoding="utf-8")
    print(f"Wrote {len(kris)} months, {len(risks)} open items, {len(decisions)} executive asks, {len(events)} events to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "dashboard")
