"""Rules that compare two snapshots of one vendor and say which AI changes need a person.

Rules alone set the severity and who decides. Nothing here calls a model.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from .model import Policy, Snapshot, Vendor

RULES = {
    "AIW-01": "The vendor disclosed a new AI processing role",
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
    source_capture: dt.date | None = None


def _any(patterns, text: str) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def canon_name(name: str, policy: Policy) -> str:
    """A company name compared without case, punctuation or a legal suffix: "Cohere Inc." is "cohere"."""
    words = re.sub(r"[^\w\s]", " ", name.lower()).split()
    while len(words) > 1 and words[-1] in policy.legal_suffixes:
        words.pop()
    return " ".join(words)


def is_ai_provider(name: str, purpose: str, policy: Policy) -> bool:
    known = {canon_name(p, policy) for p in policy.known_model_providers}
    if canon_name(name, policy) in known:
        return True
    return _any(policy.ai_purpose_patterns, purpose)


def canon_loc(loc: str, policy: Policy) -> str:
    """A location under one name: "USA" is "United States"."""
    aliases = {k.lower(): v for k, v in (policy.location_aliases or {}).items()}
    return aliases.get(loc.strip().lower(), loc.strip())


def allowed_loc(loc: str, allowed, policy: Policy) -> bool:
    """True if the contract allows the location, directly or through a group such as the European Union."""
    where = canon_loc(loc, policy)
    names = {canon_loc(a, policy) for a in allowed}
    if where in names:
        return True
    groups = policy.location_groups or {}
    return any(where in groups.get(g, ()) for g in names)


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


def detect(vendor: Vendor, prev: Snapshot, new: Snapshot, policy: Policy,
           first_seen: dict | None = None) -> list[Finding]:
    """Findings for one vendor between two consecutive snapshots.

    first_seen maps an AI subprocessor's name to the capture that first listed it as AI, so an
    effective date pulled forward later is measured from when you first had notice.
    """
    found: list[Finding] = []
    exp = exposure(vendor, policy)
    c = vendor.contract
    when = new.captured

    def add(rule, severity, subject, before, after, why, quotes, route, contract=None, deadline=None):
        found.append(Finding(vendor=vendor.id, rule=rule, detected=when, severity=severity,
                             subject=subject, title=RULES[rule], before=before, after=after, source_capture=new.captured,
                             quotes=quotes, why=why, decide=route["decide"], consult=route["consult"],
                             apply=route["apply"], contract=contract or [], objection_deadline=deadline))

    # AIW-01 and AIW-07: AI subprocessors that are new, or newly described as AI, and the notice given.
    # Names are compared without legal suffixes, so "Cohere" and "Cohere Inc." are one company.
    old_subs = {canon_name(x.name, policy): x for x in prev.subprocessors}
    first_seen = first_seen or {}

    def short_notice(sp, seen, deadline, line, before=None):
        notice = (sp.effective - seen).days
        if notice < c.notice_days:
            add("AIW-07", "medium", sp.name, before or f"contract requires {c.notice_days} days' notice",
                f"{max(notice, 0)} days between first seen and effective date",
                "Short notice cuts the time you have to assess or object.",
                quote(new, sp.name) or [line],
                _route(vendor, policy, privacy=False, procurement=True),
                [f"Contract notice period: {c.notice_days} days; notice seen: {max(notice, 0)} days."],
                deadline)

    for sp in new.subprocessors:
        if not is_ai_provider(sp.name, sp.purpose, policy):
            continue
        key = canon_name(sp.name, policy)
        old = old_subs.get(key)
        line = f"Subprocessor added: {sp.name} ({sp.purpose}, {sp.location}), effective {sp.effective.isoformat()}"
        if old is not None and is_ai_provider(old.name, old.purpose, policy):
            # Already an AI provider: only an effective date pulled forward can matter (AIW-07).
            seen = first_seen.get(key, prev.captured)
            if sp.effective < old.effective and (old.effective - seen).days >= c.notice_days:
                deadline = max(sp.effective, seen + dt.timedelta(days=c.notice_days)) if c.right_to_object else None
                short_notice(sp, seen, deadline, f"{sp.name} effective date moved from "
                             f"{old.effective.isoformat()} to {sp.effective.isoformat()}",
                             before=f"effective {old.effective.isoformat()}, first seen {seen.isoformat()}")
            continue
        notes, deadline = [], None
        outside = not allowed_loc(sp.location, c.allowed_locations, policy)
        if outside:
            notes.append(f"The vendor lists {sp.name} in {place(sp.location)}. Confirm whether this tenant uses that location under its contract.")
        if c.right_to_object:
            deadline = max(sp.effective, when + dt.timedelta(days=c.notice_days))
            notes.append(f"The contract gives a right to object; object by {deadline.isoformat()}.")
        if old is None:
            before, why = "not listed", "Confirm whether this tenant sends customer data to the newly listed provider."
        else:
            before = f"listed for {old.purpose}"
            line = f"Subprocessor re-described: {sp.name} now does {sp.purpose}, effective {sp.effective.isoformat()}"
            why = "The provider’s disclosed purpose now includes AI. Check which tenant workflows use it."
        add("AIW-01", exp, sp.name, before, line, why,
            quote(new, sp.name) or [line],
            _route(vendor, policy, privacy=True, procurement=outside), notes, deadline)
        short_notice(sp, when, deadline, line)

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
    subs = {canon_name(x.name, policy) for x in new.subprocessors}
    old_subs_c = {canon_name(x.name, policy) for x in prev.subprocessors}
    old_feats = {f.name.lower(): f for f in prev.features}
    for f in new.features:
        old = old_feats.get(f.name.lower())
        risky_on = f.default == "on" and f.customer_content
        if old is None:
            sev = exp if risky_on else "low"
            add("AIW-03", sev, f.name, "not offered",
                f"{f.name}: default {f.default}, uses your content: {'yes' if f.customer_content else 'no'}",
                "The vendor lists a new feature. Confirm whether the tenant setting permits it to process client content.",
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
        provider_changed = old is not None and \
            canon_name(old.model_provider, policy) != canon_name(f.model_provider, policy)
        undisclosed = f.model_provider.lower() != "in-house" and canon_name(f.model_provider, policy) not in subs
        was_undisclosed = old is not None and old.model_provider.lower() != "in-house" and \
            canon_name(old.model_provider, policy) not in old_subs_c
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
    before_locs = {canon_loc(x, policy) for x in prev.locations}
    for loc in new.locations:
        if canon_loc(loc, policy) in before_locs or allowed_loc(loc, c.allowed_locations, policy):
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
    ai_subs = {canon_name(x.name, policy) for x in new.subprocessors if is_ai_provider(x.name, x.purpose, policy)}
    old_carved = {canon_name(x, policy) for x in prev.carved_out}
    for name in new.carved_out:
        if canon_name(name, policy) in ai_subs and canon_name(name, policy) not in old_carved:
            add("AIW-06", "medium", name, "covered or not listed", f"{name} carved out of the SOC 2 report",
                "This report carves out the provider. Request assurance covering the relevant service and period.",
                quote(new, "carve") or [f"Carved out of SOC 2: {name}"],
                _route(vendor, policy, privacy=False, tprm=True))

    # AIW-09: AI wording changed that no structured change explains
    words, tokens, reduced = _explained(prev, new, policy)
    added = []
    for section in sorted(new.text):
        before = {_norm(x) for x in sentences(prev.text.get(section, ""))}
        for sent in sentences(new.text[section]):
            if _norm(sent) in before or not _any(policy.ai_terms, sent):
                continue
            low = sent.lower()
            if any(w in low for w in words):
                continue
            strong = _strong(sent, policy)
            # A sentence about your data and training is explained only by a structured change it names.
            if not strong and tokens & set(re.findall(r"[a-z][a-z-]+", low)):
                continue
            if not strong and reduced and _any(policy.reduction_terms, sent) and \
                    not _any(policy.condition_terms, sent):
                continue
            added.append(sent)
    if added:
        strong = any(_strong(x, policy) for x in added)
        sev = "medium" if strong and exp in ("high", "medium") else "low"
        add("AIW-09", sev, "AI wording", "earlier wording", f"{len(added)} new or changed sentence(s) about AI",
            "The vendor's own words about AI changed with no matching change in its terms; a person should read them.",
            added[:3], _route(vendor, policy, privacy=sev == "medium"))
    return found


def _strong(sentence: str, policy: Policy) -> bool:
    """The sentence says the vendor may use your data to train or improve models."""
    return _any(policy.customer_data_terms, sentence) and _any(policy.improvement_terms, sentence)


GENERIC = {"data", "content", "model", "models", "assistant", "feature", "features", "service", "services",
           "customer", "customers", "client", "clients", "smart", "search", "insights", "summary", "summaries",
           "support", "platform", "cloud", "systems", "labs", "analytics", "your", "with", "from", "and", "for"}


def _explained(prev: Snapshot, new: Snapshot, policy: Policy) -> tuple[set[str], set[str], bool]:
    """What structured changes in this capture already account for, so the wording rule skips them.

    Returns the full names and words that explain a sentence, the shorter name words that explain a
    sentence which is not about training on your data, and whether the capture reduced AI use.
    """
    words: set[str] = set()
    old_s = {canon_name(x.name, policy): x for x in prev.subprocessors}
    new_s = {canon_name(x.name, policy): x for x in new.subprocessors}
    changed_s = (old_s.keys() ^ new_s.keys()) | {n for n in old_s.keys() & new_s.keys() if old_s[n] != new_s[n]}
    for n in changed_s:
        for x in (old_s.get(n), new_s.get(n)):
            if x:
                words |= {x.name.lower(), n}
    old_f = {f.name.lower(): f for f in prev.features}
    new_f = {f.name.lower(): f for f in new.features}
    changed_f = set()
    for n in old_f.keys() | new_f.keys():
        a, b = old_f.get(n), new_f.get(n)
        if a != b:
            changed_f.add(n)
            words.add(n)
            words |= {x.model_provider.lower() for x in (a, b) if x}
    if prev.training != new.training:
        words |= {"train", "improv", "fine-tun", "fine tun"}
    if prev.retention_days != new.retention_days:
        words |= {"retain", "retention"}
    words |= {canon_loc(x, policy).lower() for x in
              {canon_loc(y, policy) for y in prev.locations} ^ {canon_loc(y, policy) for y in new.locations}}
    words |= {x.lower() for x in set(prev.carved_out) ^ set(new.carved_out)}
    if (prev.soc2_period_end, prev.soc2_opinion) != (new.soc2_period_end, new.soc2_opinion):
        words.add("soc 2")
    words.discard("in-house")
    tokens = {t for n in changed_f | changed_s for t in re.findall(r"[a-z][a-z-]+", n)
              if len(t) >= 5 and t not in GENERIC}
    order = policy.training_order
    ai_gone = any(is_ai_provider(x.name, x.purpose, policy) for k, x in old_s.items() if k not in new_s)
    feat_gone = any(n not in new_f for n in old_f) or any(
        old_f[n].default == "on" and new_f[n].default == "off" for n in old_f.keys() & new_f.keys())
    reduced = ai_gone or feat_gone or order.index(new.training) < order.index(prev.training)
    return {w for w in words if w}, tokens, reduced


def assurance_lapses(vendor: Vendor, history: list[Snapshot], as_of: dt.date, policy: Policy) -> list[Finding]:
    """Time-based check over the whole history: a SOC 2 report went stale before a newer one arrived.

    A report is stale the day after it turns assurance_max_age_days old. Each report can lapse once.
    """
    out = []
    seen_max = None
    for i, snap in enumerate(history):
        end = snap.soc2_period_end
        if seen_max is not None and end <= seen_max:
            continue
        seen_max = end
        lapse = end + dt.timedelta(days=policy.assurance_max_age_days + 1)
        renewed = next((s.captured for s in history[i + 1:] if s.soc2_period_end > end), None)
        if lapse > as_of or (renewed is not None and renewed <= lapse):
            continue
        detected = max(lapse, snap.captured)
        sev = "high" if vendor.tier == 1 else ("medium" if vendor.tier == 2 else "low")
        route = _route(vendor, policy, privacy=False, tprm=True)
        after = f"no newer report by {lapse.isoformat()}" if renewed is None else \
            f"no newer report until {renewed.isoformat()}"
        out.append(Finding(vendor=vendor.id, rule="AIW-06", detected=detected, severity=sev, subject="SOC 2 lapsed",
                           title=RULES["AIW-06"], before=f"period ended {end.isoformat()}", after=after,
                           source_capture=snap.captured,
                           quotes=[f"SOC 2 period end: {end.isoformat()}"],
                           why="The newest assurance report is more than 15 months old.",
                           decide=route["decide"], consult=route["consult"], apply=None))
    return out


def assurance_lapse(vendor: Vendor, snap: Snapshot, as_of: dt.date, policy: Policy) -> Finding | None:
    """The lapse of one snapshot's report, kept for callers that only have the latest capture."""
    found = assurance_lapses(vendor, [snap], as_of, policy)
    return found[0] if found else None
