"""Rules that compare two snapshots of one vendor and say which AI changes need a person.

Rules alone set the severity and who decides. Nothing here calls a model.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from .model import Policy, Snapshot, Vendor

RULES = {
    "AIW-01": "A new AI provider is processing your data",
    "AIW-02": "The vendor's AI-training terms got looser",
    "AIW-03": "A new or changed AI feature uses your content",
    "AIW-04": "The vendor keeps your data longer",
    "AIW-05": "Your data can now go to a location the contract does not allow",
    "AIW-06": "The vendor's assurance no longer covers what it does",
    "AIW-07": "The vendor gave less notice than the contract requires",
    "AIW-08": "An AI feature changed or hid its model provider",
    "AIW-09": "The vendor changed what it says about AI",
}

ORDER = {"high": 3, "medium": 2, "low": 1}


@dataclass
class Finding:
    vendor: str
    rule: str
    detected: dt.date
    severity: str
    subject: str
    title: str
    before: str
    after: str
    quotes: list
    why: str
    decide: str
    consult: list = field(default_factory=list)
    apply: str | None = None
    contract: list = field(default_factory=list)
    objection_deadline: dt.date | None = None
    id: str = ""
    due: dt.date | None = None


def _any(patterns, text: str) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def is_ai_provider(name: str, purpose: str, policy: Policy) -> bool:
    if any(name.strip().lower() == p.lower() for p in policy.known_model_providers):
        return True
    return _any(policy.ai_purpose_patterns, purpose)


def exposure(vendor: Vendor, policy: Policy) -> str:
    sensitive = bool(set(vendor.data) & set(policy.sensitive_data))
    if vendor.tier == 1 and sensitive:
        return "high"
    if vendor.tier <= 2 and sensitive:
        return "medium"
    return "low"


def place(loc: str) -> str:
    return f"the {loc}" if loc in ("United States", "European Union", "United Kingdom") else loc


def lower(sev: str) -> str:
    return {"high": "medium", "medium": "low", "low": "low"}[sev]


def personal(vendor: Vendor, policy: Policy) -> bool:
    return bool(set(vendor.data) & set(policy.personal_data))


SENTENCE = re.compile(r"(?<=[.!?])\s+")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE.split(text or "") if s.strip()]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", s.lower())).strip()


def quote(snapshot: Snapshot, needle: str) -> list[str]:
    """Exact sentences from the vendor's own text that mention the needle."""
    out = []
    for section in sorted(snapshot.text):
        for s in sentences(snapshot.text[section]):
            if needle.lower() in s.lower():
                out.append(s)
    return out[:2]


def _route(vendor: Vendor, policy: Policy, *, privacy: bool, procurement: bool = False,
           tprm: bool = False, apply: bool = False) -> dict:
    consult = []
    if privacy and personal(vendor, policy):
        consult.append("privacy")
    if procurement:
        consult.append("procurement")
    if tprm:
        consult.append("tprm")
    return {"decide": vendor.business_owner, "consult": consult,
            "apply": vendor.technical_owner if apply else None}


def detect(vendor: Vendor, prev: Snapshot, new: Snapshot, policy: Policy) -> list[Finding]:
    """Findings for one vendor between two consecutive snapshots."""
    found: list[Finding] = []
    exp = exposure(vendor, policy)
    c = vendor.contract
    when = new.captured

    def add(rule, severity, subject, before, after, why, quotes, route, contract=None, deadline=None):
        found.append(Finding(vendor=vendor.id, rule=rule, detected=when, severity=severity,
                             subject=subject, title=RULES[rule], before=before, after=after,
                             quotes=quotes, why=why, decide=route["decide"], consult=route["consult"],
                             apply=route["apply"], contract=contract or [], objection_deadline=deadline))

    # AIW-01 and AIW-07: new AI subprocessors, and whether the notice met the contract
    old_names = {s.name.lower() for s in prev.subprocessors}
    new_names = {s.name.lower() for s in new.subprocessors}
    for sp in new.subprocessors:
        if sp.name.lower() in old_names or not is_ai_provider(sp.name, sp.purpose, policy):
            continue
        notes, deadline = [], None
        outside = sp.location not in c.allowed_locations
        if outside:
            notes.append(f"{sp.name} processes data in {place(sp.location)}, which the contract does not allow.")
        if c.right_to_object:
            deadline = max(sp.effective, when + dt.timedelta(days=c.notice_days))
            notes.append(f"The contract gives a right to object; object by {deadline.isoformat()}.")
        line = f"Subprocessor added: {sp.name} ({sp.purpose}, {sp.location}), effective {sp.effective.isoformat()}"
        add("AIW-01", exp, sp.name, "not listed", line,
            "A model provider that was never assessed now receives your data.",
            quote(new, sp.name) or [line],
            _route(vendor, policy, privacy=True, procurement=outside), notes, deadline)
        notice = (sp.effective - when).days
        if notice < c.notice_days:
            add("AIW-07", "medium", sp.name, f"contract requires {c.notice_days} days' notice",
                f"{max(notice, 0)} days between first seen and effective date",
                "Short notice cuts the time you have to assess or object.",
                quote(new, sp.name) or [line],
                _route(vendor, policy, privacy=False, procurement=True),
                [f"Contract notice period: {c.notice_days} days; notice seen: {max(notice, 0)} days."],
                deadline)

    # AIW-02: training terms
    order = policy.training_order
    if order.index(new.training) > order.index(prev.training):
        breach = c.ai_training == "prohibited" and new.training in ("opt_out", "always") or \
            c.ai_training == "opt_in_only" and new.training in ("opt_out", "always")
        if new.training == "opt_in" and not breach:
            sev = "low"
        elif new.training == "always":
            sev = "high" if set(vendor.data) & set(policy.sensitive_data) else "medium"
        else:
            sev = exp if exp != "low" else "medium"
        if breach:
            sev = "high"
        notes = [f"The contract says AI training on your data is {c.ai_training.replace('_', ' ')}."] if breach else []
        add("AIW-02", sev, "AI training", prev.training.replace("_", " "), new.training.replace("_", " "),
            "Your data may now be used to train the vendor's models unless someone acts.",
            quote(new, "train") or [f"AI training on customer data: {new.training.replace('_', ' ')}"],
            _route(vendor, policy, privacy=True, procurement=breach, apply=new.training == "opt_out"), notes)

    # AIW-03 and AIW-08: AI features
    subs = {s.name.lower() for s in new.subprocessors}
    old_feats = {f.name.lower(): f for f in prev.features}
    for f in new.features:
        old = old_feats.get(f.name.lower())
        risky_on = f.default == "on" and f.customer_content
        if old is None:
            sev = exp if risky_on else "low"
            add("AIW-03", sev, f.name, "not offered",
                f"{f.name}: default {f.default}, uses your content: {'yes' if f.customer_content else 'no'}",
                "An AI feature nobody reviewed is " + ("already on for your users." if risky_on else "available to switch on."),
                quote(new, f.name) or [f"New AI feature: {f.name}"],
                _route(vendor, policy, privacy=f.customer_content, apply=True))
        else:
            was_risky = old.default == "on" and old.customer_content
            if risky_on and not was_risky:
                add("AIW-03", exp, f.name,
                    f"default {old.default}, uses your content: {'yes' if old.customer_content else 'no'}",
                    f"default {f.default}, uses your content: yes",
                    "An AI feature now processes your content by default.",
                    quote(new, f.name) or [f"{f.name} is now on by default"],
                    _route(vendor, policy, privacy=True, apply=True))
        provider_changed = old is not None and old.model_provider.lower() != f.model_provider.lower()
        undisclosed = f.model_provider.lower() != "in-house" and f.model_provider.lower() not in subs
        was_undisclosed = old is not None and old.model_provider.lower() != "in-house" and \
            old.model_provider.lower() not in {s.name.lower() for s in prev.subprocessors}
        if provider_changed or (undisclosed and not was_undisclosed):
            if undisclosed:
                sev = "high" if set(vendor.data) & set(policy.sensitive_data) and vendor.tier <= 2 else "medium"
                notes = [f"{f.model_provider} runs {f.name} but is not on the subprocessor list."]
            else:
                sev, notes = lower(exp), []
            add("AIW-08", sev, f.name, old.model_provider if old else "not offered", f.model_provider,
                "The model behind a feature you rely on changed" + (" to a provider the vendor has not disclosed." if undisclosed else "."),
                quote(new, f.model_provider) or [f"{f.name} model provider: {f.model_provider}"],
                _route(vendor, policy, privacy=True, procurement=undisclosed), notes)

    # AIW-04: retention
    if new.retention_days > prev.retention_days:
        breach = new.retention_days > c.max_retention_days
        sev = "high" if breach else lower(exp)
        notes = [f"The contract allows at most {c.max_retention_days} days."] if breach else []
        add("AIW-04", sev, "retention", f"{prev.retention_days} days", f"{new.retention_days} days",
            "Data kept longer is exposed longer, including prompts and AI outputs.",
            quote(new, "retain") or quote(new, "retention") or [f"Retention: {new.retention_days} days"],
            _route(vendor, policy, privacy=True, procurement=breach), notes)

    # AIW-05: locations
    for loc in new.locations:
        if loc in prev.locations or loc in c.allowed_locations:
            continue
        sev = "high" if set(vendor.data) & set(policy.sensitive_data) else "medium"
        add("AIW-05", sev, loc, ", ".join(prev.locations), ", ".join(new.locations),
            "Data can now be processed somewhere the contract does not allow.",
            quote(new, loc) or [f"Processing locations: {', '.join(new.locations)}"],
            _route(vendor, policy, privacy=True, procurement=True),
            [f"Allowed locations: {', '.join(c.allowed_locations)}."])

    # AIW-06: assurance changes visible in a new snapshot
    if new.soc2_opinion == "qualified" and prev.soc2_opinion != "qualified":
        add("AIW-06", "high" if vendor.tier == 1 else "medium", "SOC 2 opinion", prev.soc2_opinion, "qualified",
            "The auditor found that controls did not operate as described.",
            quote(new, "qualified") or ["SOC 2 opinion: qualified"],
            _route(vendor, policy, privacy=False, tprm=True))
    ai_subs = {s.name.lower() for s in new.subprocessors if is_ai_provider(s.name, s.purpose, policy)}
    for name in new.carved_out:
        if name.lower() in ai_subs and name not in prev.carved_out:
            add("AIW-06", "medium", name, "covered or not listed", f"{name} carved out of the SOC 2 report",
                "The SOC 2 report leaves out the AI provider, so no auditor has tested it for you.",
                quote(new, "carve") or [f"Carved out of SOC 2: {name}"],
                _route(vendor, policy, privacy=False, tprm=True))

    # AIW-09: AI wording changed that no structured change explains
    explained = _explained(prev, new)
    added = []
    for section in sorted(new.text):
        before = {_norm(s) for s in sentences(prev.text.get(section, ""))}
        for s in sentences(new.text[section]):
            if _norm(s) in before or not _any(policy.ai_terms, s):
                continue
            if any(e in s.lower() for e in explained):
                continue
            added.append(s)
    if added:
        strong = any(_any(policy.customer_data_terms, s) and _any(policy.improvement_terms, s) for s in added)
        sev = "medium" if strong and exp in ("high", "medium") else "low"
        add("AIW-09", sev, "AI wording", "earlier wording", f"{len(added)} new or changed sentence(s) about AI",
            "The vendor's own words about AI changed with no matching change in its terms; a person should read them.",
            added[:3], _route(vendor, policy, privacy=sev == "medium"))
    return found


def _explained(prev: Snapshot, new: Snapshot) -> set[str]:
    """Words that a structured change already accounts for, so the wording rule skips them."""
    words: set[str] = set()
    old_s = {s.name.lower(): s for s in prev.subprocessors}
    new_s = {s.name.lower(): s for s in new.subprocessors}
    words |= {n for n in old_s.keys() ^ new_s.keys()}
    words |= {n for n in old_s.keys() & new_s.keys() if old_s[n] != new_s[n]}
    old_f = {f.name.lower(): f for f in prev.features}
    new_f = {f.name.lower(): f for f in new.features}
    for n in old_f.keys() | new_f.keys():
        a, b = old_f.get(n), new_f.get(n)
        if a != b:
            words.add(n)
            words |= {x.model_provider.lower() for x in (a, b) if x}
    if prev.training != new.training:
        words.add("train")
    if prev.retention_days != new.retention_days:
        words |= {"retain", "retention"}
    words |= {loc.lower() for loc in set(prev.locations) ^ set(new.locations)}
    words |= {c.lower() for c in set(prev.carved_out) ^ set(new.carved_out)}
    if (prev.soc2_period_end, prev.soc2_opinion) != (new.soc2_period_end, new.soc2_opinion):
        words.add("soc 2")
    words.discard("in-house")
    return {w for w in words if w}


def assurance_lapse(vendor: Vendor, snap: Snapshot, as_of: dt.date, policy: Policy) -> Finding | None:
    """A time-based check: the latest SOC 2 report is too old to rely on."""
    lapse = snap.soc2_period_end + dt.timedelta(days=policy.assurance_max_age_days + 1)
    if as_of < lapse:
        return None
    sev = "high" if vendor.tier == 1 else ("medium" if vendor.tier == 2 else "low")
    route = _route(vendor, policy, privacy=False, tprm=True)
    return Finding(vendor=vendor.id, rule="AIW-06", detected=lapse, severity=sev, subject="SOC 2 lapsed",
                   title=RULES["AIW-06"], before=f"period ended {snap.soc2_period_end.isoformat()}",
                   after=f"no newer report by {lapse.isoformat()}",
                   quotes=[f"Latest SOC 2 period end: {snap.soc2_period_end.isoformat()}"],
                   why="The newest assurance report is more than 15 months old.",
                   decide=route["decide"], consult=route["consult"], apply=None)
