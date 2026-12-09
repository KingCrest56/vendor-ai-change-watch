"""Prove the watch still works: plant each kind of AI change into a copy of every vendor's
latest capture and check the right rule fires. Run weekly; a miss is a failed control."""
from __future__ import annotations

import dataclasses
import datetime as dt

from .model import Feature, Snapshot, Subprocessor
from .rules import detect

WEEK = dt.timedelta(days=7)


def _with(s: Snapshot, **changes) -> Snapshot:
    return dataclasses.replace(s, **changes)


def _base(s: Snapshot) -> Snapshot:
    """A clean starting point so every planted change is a real change."""
    feats = tuple(f for f in s.features if f.name != "Selftest Assist") + (
        Feature("Selftest Assist", "off", True, "in-house"),)
    return _with(s, features=feats, training="never", soc2_opinion="unqualified",
                 text={**s.text, "selftest": "Our product helps teams work together."})


def _plants(s: Snapshot, v, policy):
    later = s.captured + WEEK
    c = v.contract
    sp = Subprocessor("Selftest Models", "Generative AI model provider", "Selftest Land", later + dt.timedelta(days=60))
    feats_on = tuple(dataclasses.replace(f, default="on") if f.name == "Selftest Assist" else f for f in s.features)
    feats_new = s.features + (Feature("Selftest Writer", "on", True, "in-house"),)
    feats_hidden = tuple(dataclasses.replace(f, model_provider="Undisclosed Labs") if f.name == "Selftest Assist" else f
                         for f in s.features)
    return [
        ("new AI subprocessor", "AIW-01", _with(s, subprocessors=s.subprocessors + (sp,))),
        ("AI training turned on", "AIW-02", _with(s, training="always")),
        ("new AI feature on by default", "AIW-03", _with(s, features=feats_new)),
        ("AI feature switched on by default", "AIW-03", _with(s, features=feats_on)),
        ("retention beyond the contract", "AIW-04", _with(s, retention_days=max(s.retention_days, c.max_retention_days) + 30)),
        ("location the contract does not allow", "AIW-05", _with(s, locations=s.locations + ("Selftest Land",))),
        ("qualified SOC 2 opinion", "AIW-06", _with(s, soc2_opinion="qualified")),
        ("AI subprocessor with short notice", "AIW-07", _with(s, subprocessors=s.subprocessors + (
            dataclasses.replace(sp, effective=later),))) if c.notice_days > 0 else None,
        ("undisclosed model provider", "AIW-08", _with(s, features=feats_hidden)),
        ("new AI wording", "AIW-09", _with(s, text={**s.text, "selftest": s.text["selftest"] +
                                                     " Customer content may be used to train our AI models."})),
    ]


def run(vendors, snaps, policy, as_of: dt.date) -> tuple[int, int, list[str]]:
    caught, total, misses = 0, 0, []
    for vid in sorted(vendors):
        history = [s for s in snaps[vid] if s.captured <= as_of]
        if not history:
            continue
        base = _base(history[-1])
        for plant in _plants(base, vendors[vid], policy):
            if plant is None:
                continue
            name, rule, changed = plant
            changed = _with(changed, captured=base.captured + WEEK)
            total += 1
            if any(f.rule == rule for f in detect(vendors[vid], base, changed, policy)):
                caught += 1
            else:
                misses.append(f"{vid}: {name} ({rule}) was not caught")
    return caught, total, misses
