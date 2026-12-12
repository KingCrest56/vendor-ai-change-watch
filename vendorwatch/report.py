"""What people read: the issue for each change, the weekly owner list, the monthly page for
executives, and CSV files for Excel or Power BI."""
from __future__ import annotations

import csv
import datetime as dt
import re
import statistics
from pathlib import Path

import yaml

from .engine import Item
from .model import PLACEHOLDER
from .rules import ORDER, RULES

MARK = "<!-- vendorwatch:{id} -->"


def lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]
STATE = {"open": "Awaiting decision", "past_due": "Past due", "decided": "Decided", "lapsed": "Decision expired"}
OUTCOME_HELP = {
    "accept": "keep using it as it is (high severity needs the consulted roles to co-sign)",
    "turn_off": "switch the feature or setting off for our tenant (link the change ticket)",
    "renegotiate": "ask the vendor to change it under the contract (link the Procurement ticket)",
    "object": "use the contract's right to object, before the deadline (link the notice sent)",
    "exit": "stop using the vendor for this data (link the exit plan)",
}


def md_safe(text: str) -> str:
    """Vendor text is untrusted: stop it from forming links, images, HTML or mentions in GitHub."""
    text = str(text).replace("\r", " ").replace("\n", " ")
    text = re.sub(r"([\\`*_\[\]<>|#!])", r"\\\1", text)
    return text.replace("@", "@​")


def owner_label(owners, role: str) -> str:
    r = owners.roles.get(role, {})
    return f"{r.get('name', role)}, {r.get('title', '')} (`{role}`)" if r else f"`{role}`"


def decision_template(item: Item, vendor) -> dict:
    f = item.finding
    co = sorted(f.consult)
    renewal = vendor.contract.renewal
    return {
        "change": f.id,
        "outcome": f"{PLACEHOLDER}accept|turn_off|renegotiate|object|exit",
        "decided_by": f.decide,
        "co_signed_by": co,
        "date": f"{PLACEHOLDER}YYYY-MM-DD",
        "expires": f"{PLACEHOLDER}YYYY-MM-DD (at most 12 months, and not after renewal {renewal})",
        "evidence": [f"{PLACEHOLDER}ticket ID like CHG-1234 or an https link"],
        "rationale": f"{PLACEHOLDER}why, in a sentence or two",
    }


def issue_title(item: Item, vendor) -> str:
    f = item.finding
    return f"[{f.severity.upper()}] {vendor.name}: {lower_first(f.title)} ({f.subject})"


def issue_body(item: Item, vendor, owners, note: str, note_source: str, compare_url: str | None = None) -> str:
    f = item.finding
    lines = [MARK.format(id=f.id),
             f"**{md_safe(vendor.name)}** ({vendor.service}, Tier {vendor.tier}) · change `{f.id}` · "
             f"**{f.severity}** · due **{f.due}** · {STATE[item.state]}", "",
             "### What changed", "",
             f"- Before: {md_safe(f.before)}", f"- After: {md_safe(f.after)}", "",
             "Evidence from the disclosure or its structured fields", ""]
    if f.source_capture:
        lines += [f"Source capture: `snapshots/{f.vendor}/{f.source_capture}.yaml`", ""]
    lines += [f"> {md_safe(q)}" for q in f.quotes] + [""]
    lines += ["### Why it matters", "", md_safe(f.why)]
    if f.contract:
        lines += [""] + [f"- {md_safe(c)}" for c in f.contract]
    lines += ["", f"_Plain-language note ({'fixed explanation with AI-selected vendor excerpts' if note_source == 'ai' else 'fixed template'}):_ {md_safe(note)}", "",
              "### Who decides", "",
              f"- **Decides:** {owner_label(owners, f.decide)}"]
    if f.consult:
        lines.append(f"- **Co-signs if high severity:** {', '.join(owner_label(owners, c) for c in f.consult)}")
    if f.apply:
        lines.append(f"- **Applies a setting change:** {owner_label(owners, f.apply)}")
    lines += ["", "### How to decide", "",
              "Pick one outcome and record it as a pull request that adds `decisions/" + f.id + ".yaml`. "
              "The check validates the declared owner, required co-signatures and evidence references. An objection must meet the contract deadline.", ""]
    lines += [f"- `{k}`: {v}" for k, v in OUTCOME_HELP.items()]
    if compare_url:
        lines += ["", f"**[Open the prepared decision]({compare_url})**: fill in the blanks and merge. Merging is your Apply."]
    else:
        tmpl = yaml.safe_dump(decision_template(item, vendor), sort_keys=False, width=200)
        lines += ["", "```yaml", tmpl.rstrip(), "```"]
    lines += ["", "_Nothing changes until a person decides. This issue closes itself when a valid decision is merged._"]
    return "\n".join(lines)


def weekly(items: list[Item], vendors, owners, as_of: dt.date, selftest: tuple[int, int] | None = None) -> str:
    open_items = [i for i in items if i.open]
    lines = [f"# Vendor AI changes: weekly status, {as_of}", ""]
    if selftest:
        caught, total = selftest
        lines.append(f"Self-test: **{caught} of {total}** planted AI changes caught" +
                     (" ✅" if caught == total else " ❌ the watch is missing changes; fix it before trusting this report"))
        lines.append("")
    counts = {s: sum(1 for i in open_items if i.finding.severity == s) for s in ("high", "medium", "low")}
    lines += [f"Open: {len(open_items)} (high {counts['high']}, medium {counts['medium']}, low {counts['low']}) · "
              f"past due: {sum(1 for i in items if i.state == 'past_due')} · "
              f"objection deadlines missed: {sum(1 for i in items if i.objection_missed)}", ""]
    if not open_items:
        return "\n".join(lines + ["Nothing awaits a decision."])
    lines += ["## What each owner needs to decide", ""]
    by_owner: dict[str, list[Item]] = {}
    for i in open_items:
        by_owner.setdefault(i.finding.decide, []).append(i)
    for role in sorted(by_owner):
        lines += [f"**{owner_label(owners, role)}**", ""]
        for i in sorted(by_owner[role], key=lambda i: (i.finding.due, -ORDER[i.finding.severity])):
            f = i.finding
            lines.append(f"- {STATE[i.state]}: {vendors[f.vendor].name}: {lower_first(f.title)} ({md_safe(f.subject)}), "
                         f"{f.severity}, due {f.due} (`{f.id}`)")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- monthly page for executives

def _tier1_training(items: list[Item], vendors, snaps, as_of: dt.date) -> list[str]:
    out = []
    for vid, v in sorted(vendors.items()):
        if v.tier != 1:
            continue
        history = [s for s in snaps[vid] if s.captured <= as_of]
        if history and history[-1].training in ("opt_out", "always"):
            related = [i for i in items if i.finding.vendor == vid and i.finding.rule == "AIW-02"]
            if not related or any(i.open for i in related):
                out.append(vid)
    return out


def kris(items: list[Item], vendors, snaps, as_of: dt.date, month_start: dt.date, selftest: tuple[int, int]):
    open_items = [i for i in items if i.open]
    past_due = [i for i in items if i.state == "past_due"]
    missed_now = [i for i in items if i.objection_missed and i.finding.objection_deadline >= month_start]
    lapsed = [i for i in items if i.state == "lapsed"]
    decided_in_month = [i for i in items if i.first_decided and month_start <= i.first_decided <= as_of]
    days = [(i.first_decided - i.finding.detected).days for i in decided_in_month]
    median = statistics.median(days) if days else None
    t1 = _tier1_training(items, vendors, snaps, as_of)
    caught, total = selftest
    highs = sum(1 for i in open_items if i.finding.severity == "high")
    return [
        ("AI changes awaiting a decision", f"{len(open_items)} ({highs} high)", "Watch" if open_items else "On target",
         "Target: none older than its due date. Each is a vendor change nobody has accepted yet."),
        ("Past their decision date", str(len(past_due)), "Action needed" if past_due else "On target",
         "Target: 0. High: 10 days, medium: 30, low: 60, and sooner when an objection deadline applies."),
        ("Objection deadlines missed this month", str(len(missed_now)), "Action needed" if missed_now else "On target",
         "Target: 0. After the deadline the contract's right to object is gone."),
        ("Tier 1 vendors that may train on our data, undecided", str(len(t1)), "Action needed" if t1 else "On target",
         "Target: 0. Opt out, object or renegotiate."),
        ("Median days from detection to decision", "–" if median is None else f"{median:g}",
         "On target" if median is None or median <= 10 else "Watch",
         "For decisions made this month. Target: 10 days or fewer."),
        ("Decisions expired or reopened at renewal", str(len(lapsed)), "Watch" if lapsed else "On target",
         "A contract renewal reopens every AI decision on that vendor."),
        ("Watch self-test (planted changes caught)", f"{caught} of {total}", "On target" if caught == total else "Action needed",
         "Known AI changes are planted every week to prove the watch still catches them."),
    ]


def exec_decisions(items: list[Item], vendors, owners, snaps, as_of: dt.date, month_start: dt.date | None = None) -> list[str]:
    """What the monthly page asks executives to decide or push. Rules, not judgment, raise each one."""
    month_start = month_start or as_of.replace(day=1)
    asks = []
    for i in items:
        f = i.finding
        owner = owners.roles[f.decide]["title"]
        name = vendors[f.vendor].name
        if i.state == "past_due" and f.severity == "high":
            asks.append((0, f"Escalate: {name}, {lower_first(f.title)} ({f.subject}). "
                            f"{owner} has not decided; {(as_of - f.due).days} days past due."))
        if i.objection_missed and month_start <= f.objection_deadline <= as_of:
            asks.append((1, f"{name}: the right to object to {f.subject} lapsed on {f.objection_deadline} without a "
                            f"decision in time. {owner} to choose between renegotiating and exiting."))
        if i.open and f.objection_deadline and as_of <= f.objection_deadline <= as_of + dt.timedelta(days=14):
            asks.append((2, f"Decide on {name}'s new AI provider ({f.subject}) by {f.objection_deadline}; "
                            f"after that the right to object is gone."))
    for vid in _tier1_training(items, vendors, snaps, as_of):
        owner = owners.roles[vendors[vid].business_owner]["title"]
        asks.append((3, f"{vendors[vid].name} may now train AI on our data. {owner} to opt out, object or renegotiate."))
    seen, out = set(), []
    for _, a in sorted(asks):
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out[:5]


def monthly(month: str, items: list[Item], prev_kris, vendors, owners, snaps, as_of: dt.date,
            selftest: tuple[int, int], organization: str = "Acme Financial (fictional)") -> tuple[str, list]:
    start = dt.date.fromisoformat(month + "-01")
    k = kris(items, vendors, snaps, as_of, start, selftest)
    statuses = [s for _, _, s, _ in k]
    overall = "Action needed" if "Action needed" in statuses else ("Watch" if "Watch" in statuses else "On target")
    label = start.strftime("%B %Y")
    lines = [f"# Vendor AI change report: {label}", "",
             f"{organization} · for the CEO and the executive committee · as of {as_of} · **Overall: {overall}**", "",
             "Every vendor we approved can add AI between reviews. This page shows what changed, who has decided, "
             "and what needs an executive. It is built only from the weekly watch; nothing here is typed by hand.", "",
             "## Key risk indicators", "", "| Indicator | This month | Last month | Status |", "|---|---|---|---|"]
    prev = {name: val for name, val, _, _ in (prev_kris or [])}
    for name, val, status, _ in k:
        lines.append(f"| {name} | {val} | {prev.get(name, '–')} | {status} |")
    lines += ["", "<details><summary>What each indicator means</summary>", ""]
    lines += [f"- **{name}:** {meaning}" for name, _, _, meaning in k]
    lines += ["", "</details>", "", "## Decisions needed from executives", ""]
    asks = exec_decisions(items, vendors, owners, snaps, as_of, start)
    lines += [f"{n}. {a}" for n, a in enumerate(asks, 1)] if asks else ["None this month."]
    new = [i for i in items if start <= i.finding.detected <= as_of]
    made = [i for i in items if i.first_decided and start <= i.first_decided <= as_of]
    lines += ["", "## What happened this month", "",
              f"- {len(new)} AI change(s) detected across {len({i.finding.vendor for i in new})} vendor(s)."]
    for i in sorted(new, key=lambda i: (-ORDER[i.finding.severity], i.finding.detected))[:6]:
        f = i.finding
        lines.append(f"  - {vendors[f.vendor].name}: {lower_first(f.title)} ({md_safe(f.subject)}), {f.severity}")
    renewed = [i for i in items if i.decision and i.first_decided and i.decision.date != i.first_decided
               and start <= i.decision.date <= as_of]
    lines.append(f"- {len(made)} decision(s) recorded by owners" +
                 (f", and {len(renewed)} re-decided at contract renewal." if renewed else "."))
    open_items = sorted([i for i in items if i.open], key=lambda i: (-ORDER[i.finding.severity], i.finding.due))
    lines += ["", "## Top open items and who owns them", ""]
    if open_items:
        lines += ["| Vendor | Change | Severity | Decides | Due | Status |", "|---|---|---|---|---|---|"]
        for i in open_items[:8]:
            f = i.finding
            lines.append(f"| {vendors[f.vendor].name} | {f.title} ({md_safe(f.subject)}) | {f.severity} | "
                         f"{owners.roles[f.decide]['title']} | {f.due} | {STATE[i.state]} |")
    else:
        lines.append("No open items.")
    lines += ["", "_Fictional company and vendors. Rules set severity and due dates; owners decide; the optional AI note only explains._"]
    return "\n".join(lines) + "\n", k


# ---------------------------------------------------------------- CSV for Excel or Power BI

def export_csv(items: list[Item], vendors, folder: Path) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    changes = folder / "changes.csv"
    with open(changes, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "vendor_id", "vendor", "tier", "rule", "rule_title", "severity", "subject", "detected",
                    "due", "objection_deadline", "decides", "consult", "state", "outcome", "decided_on", "expires",
                    "objection_missed"])
        for i in items:
            f, d = i.finding, i.decision
            w.writerow([f.id, f.vendor, vendors[f.vendor].name, vendors[f.vendor].tier, f.rule, RULES[f.rule],
                        f.severity, f.subject, f.detected, f.due, f.objection_deadline or "", f.decide,
                        ";".join(f.consult), i.state, d.outcome if d else "", d.date if d else "",
                        d.expires if d else "", i.objection_missed])
    return [changes]
