"""Run the rules over every vendor's history and work out what is open, decided or late."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass, field

from .decisions import Decision, check
from .rules import ORDER, Finding, assurance_lapses, canon_name, detect, is_ai_provider


def findings(vendors, snaps, policy, as_of: dt.date) -> list[Finding]:
    """Every change detected on or before as_of, with a stable ID and a due date."""
    out: list[Finding] = []
    for vid in sorted(vendors):
        history = [s for s in snaps.get(vid, []) if s.captured <= as_of]
        first_seen: dict = {}
        for i, snap in enumerate(history):
            if i:
                out.extend(detect(vendors[vid], history[i - 1], snap, policy, first_seen))
            listed = {canon_name(x.name, policy): x for x in snap.subprocessors}
            for name in list(first_seen):
                if name not in listed:
                    del first_seen[name]   # removed: if it comes back, its notice starts again
            for name, x in listed.items():
                if is_ai_provider(x.name, x.purpose, policy):
                    first_seen.setdefault(name, snap.captured)
        out.extend(assurance_lapses(vendors[vid], history, as_of, policy))
    counts: dict[str, int] = defaultdict(int)
    for f in sorted(out, key=lambda f: (f.vendor, f.detected, f.rule, f.subject.lower())):
        base = f"{f.vendor}-{f.detected.isoformat()}-{f.rule}"
        counts[base] += 1
        f.id = base if counts[base] == 1 else f"{base}-{counts[base]}"
        due = f.detected + dt.timedelta(days=policy.due_days[f.severity])
        if f.objection_deadline:
            due = min(due, f.objection_deadline - dt.timedelta(days=policy.object_buffer_days))
        f.due = due
    return sorted(out, key=lambda f: (-ORDER[f.severity], f.due, f.id))


@dataclass
class Item:
    finding: Finding
    state: str                 # open | past_due | decided | lapsed
    decision: Decision | None = None
    problems: list = field(default_factory=list)
    objection_missed: bool = False
    first_decided: dt.date | None = None   # the first valid decision, for time-to-decide

    @property
    def open(self) -> bool:
        return self.state != "decided"


def status(found: list[Finding], decisions: dict[str, list[Decision]], vendors, owners, policy,
           as_of: dt.date) -> list[Item]:
    """Where each change stands on as_of. The latest valid decision made by then counts."""
    items = []
    for f in found:
        made = [d for d in decisions.get(f.id, []) if d.date <= as_of]
        checked = [(d, check(d, f, vendors.get(f.vendor), owners, policy, as_of)) for d in made]
        valid = [d for d, p in checked if not p]
        latest = valid[-1] if valid else None
        problems = [x for _, p in checked for x in p]
        if latest and latest.expires < as_of:
            state = "lapsed"
        elif latest:
            state = "decided"
        else:
            state = "past_due" if f.due and as_of > f.due else "open"
        missed = bool(f.objection_deadline and as_of > f.objection_deadline and
                      not any(d.date <= f.objection_deadline for d in valid))
        items.append(Item(f, state, latest or (made[-1] if made else None), problems, missed,
                          valid[0].date if valid else None))
    return items


def unknown_decisions(found: list[Finding], decisions: dict[str, list[Decision]]) -> list[str]:
    ids = {f.id for f in found}
    return [f"{ds[0].path}: no change {cid} has been detected" for cid, ds in sorted(decisions.items()) if cid not in ids]
