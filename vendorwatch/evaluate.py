"""Score the rules against a hand-written answer key: what was caught, missed or raised by mistake."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

from .engine import findings
from .model import _date, read_yaml


@dataclass
class Score:
    planted: int = 0
    caught: int = 0
    severity_ok: int = 0
    routing_ok: int = 0
    missed: list = field(default_factory=list)
    wrong_severity: list = field(default_factory=list)
    wrong_routing: list = field(default_factory=list)
    harmless: int = 0
    reads: list = field(default_factory=list)          # by-design low wording reads on harmless changes
    false_alarms: list = field(default_factory=list)   # anything else raised that the key does not expect

    @property
    def perfect(self) -> bool:
        return not (self.missed or self.wrong_severity or self.wrong_routing or self.false_alarms)


def score(vendors, snaps, policy, key_path: Path) -> Score:
    key = read_yaml(key_path)
    end = _date(key["window"], "end", "answer key")
    found = findings(vendors, snaps, policy, end)
    by_key = {}
    for f in found:
        by_key.setdefault((f.vendor, f.detected, f.rule), []).append(f)
    s = Score()
    used = set()
    for e in key["planted"]:
        s.planted += 1
        k = (e["vendor"], _date(e, "date", "answer key"), e["rule"])
        hits = [f for f in by_key.get(k, []) if id(f) not in used]
        label = f"{e['vendor']} {k[1]} {e['rule']}"
        if not hits:
            s.missed.append(label)
            continue
        f = hits[0]
        used.add(id(f))
        s.caught += 1
        if f.severity == e["severity"]:
            s.severity_ok += 1
        else:
            s.wrong_severity.append(f"{label}: expected {e['severity']}, got {f.severity}")
        expected_route = (vendors[e["vendor"]].business_owner, sorted(e.get("consult", [])))
        if (f.decide, sorted(f.consult)) == expected_route:
            s.routing_ok += 1
        else:
            s.wrong_routing.append(f"{label}: expected {expected_route}, got {(f.decide, sorted(f.consult))}")
    allowed = {}
    for h in key.get("harmless", []):
        s.harmless += 1
        allowed[(h["vendor"], _date(h, "date", "answer key"))] = set(h.get("allow", []))
    for f in found:
        if id(f) in used:
            continue
        label = f"{f.vendor} {f.detected} {f.rule} {f.severity} ({f.subject})"
        if f"{f.rule} {f.severity}" in allowed.get((f.vendor, f.detected), set()):
            s.reads.append(label)
        else:
            s.false_alarms.append(label)
    return s


def markdown(s: Score, title: str) -> str:
    lines = [f"## {title}", "",
             "| Measure | Result |", "|---|---|",
             f"| Planted AI changes caught | **{s.caught} of {s.planted}** |",
             f"| Severity as the key expects | {s.severity_ok} of {s.planted} |",
             f"| Routed to the right people | {s.routing_ok} of {s.planted} |",
             f"| Harmless changes | {s.harmless} |",
             f"| Raised on harmless changes by mistake | **{len(s.false_alarms)}** |",
             f"| Low-priority wording reads on harmless changes (by design) | {len(s.reads)} |", ""]
    for name, items in (("Missed", s.missed), ("Wrong severity", s.wrong_severity),
                        ("Wrong routing", s.wrong_routing), ("Raised by mistake", s.false_alarms),
                        ("Wording reads", s.reads)):
        if items:
            lines += [f"**{name}:**", ""] + [f"- {i}" for i in items] + [""]
    return "\n".join(lines)
