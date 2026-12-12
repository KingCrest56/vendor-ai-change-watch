"""Decisions people make about each change, the checks that keep them honest,
and a tamper-evident chain so an auditor can tell if a past decision was edited."""
from __future__ import annotations

import datetime as dt
import hashlib
from dataclasses import dataclass
from pathlib import Path

from .model import EVIDENCE_RE, OUTCOMES, PLACEHOLDER, InvalidInput, Owners, Policy, Vendor, _date, _get, read_yaml
from .rules import Finding

FIELDS = {"change", "outcome", "decided_by", "co_signed_by", "date", "expires", "evidence", "rationale"}


@dataclass(frozen=True)
class Decision:
    change: str
    outcome: str
    decided_by: str
    co_signed_by: tuple
    date: dt.date
    expires: dt.date
    evidence: tuple
    rationale: str
    path: str = ""


def _has_placeholder(value) -> bool:
    if isinstance(value, str):
        return PLACEHOLDER in value
    if isinstance(value, (list, tuple)):
        return any(_has_placeholder(v) for v in value)
    if isinstance(value, dict):
        return any(_has_placeholder(v) for v in value.values())
    return False


def parse_decision(raw, where: str) -> Decision:
    if not isinstance(raw, dict):
        raise InvalidInput(f"{where}: must be a mapping")
    if _has_placeholder(raw):
        raise InvalidInput(f"{where}: still holds a {PLACEHOLDER}… placeholder; the owner must fill it in")
    extra = set(raw) - FIELDS
    if extra:
        raise InvalidInput(f"{where}: unknown field(s) {', '.join(sorted(extra))}")
    co = raw.get("co_signed_by", [])
    ev = raw.get("evidence", [])
    for name, items in (("co_signed_by", co), ("evidence", ev)):
        if not isinstance(items, list) or not all(isinstance(i, str) and i.strip() for i in items):
            raise InvalidInput(f"{where}: '{name}' must be a list of text")
    return Decision(
        change=_get(raw, "change", str, where),
        outcome=_get(raw, "outcome", str, where, OUTCOMES),
        decided_by=_get(raw, "decided_by", str, where),
        co_signed_by=tuple(co),
        date=_date(raw, "date", where),
        expires=_date(raw, "expires", where),
        evidence=tuple(ev),
        rationale=_get(raw, "rationale", str, where),
    )


def load_decisions(folder: Path) -> tuple[dict[str, list[Decision]], list[str]]:
    """Decisions by change ID, oldest first, and parse problems (which block the gate).

    The first decision on a change is <change-id>.yaml. A later re-decision, for example when
    a decision expires at contract renewal, is <change-id>--2.yaml, --3 and so on.
    """
    out: dict[str, list[Decision]] = {}
    problems: list[str] = []
    folder = Path(folder)
    if not folder.exists():
        return out, problems
    for f in sorted(folder.glob("*.yaml")):
        where = f"{folder.name}/{f.name}"
        try:
            d = parse_decision(read_yaml(f), where)
        except InvalidInput as e:
            problems.append(str(e))
            continue
        stem, _, seq = f.stem.partition("--")
        if stem != d.change or (seq and not seq.isdigit()):
            problems.append(f"{where}: file name must be the change ID ({d.change}.yaml, or {d.change}--2.yaml for a re-decision)")
            continue
        out.setdefault(d.change, []).append(Decision(**{**d.__dict__, "path": where}))
    for cid, ds in out.items():
        ds.sort(key=lambda d: (d.date, d.path))
        dates = [d.date for d in ds]
        if len(set(dates)) != len(dates):
            problems.append(f"{folder.name}/{cid}: two decisions on the same day")
    return out, problems


def check(d: Decision, f: Finding | None, vendor: Vendor | None, owners: Owners, policy: Policy,
          today: dt.date) -> list[str]:
    """Why a decision cannot close its change. Empty means it can."""
    w = d.path or d.change
    if f is None or vendor is None:
        return [f"{w}: no change {d.change} has been detected, so there is nothing to decide"]
    p = []
    if d.decided_by != f.decide:
        p.append(f"{w}: only the vendor's business owner ({f.decide}) can decide; got {d.decided_by}")
    for c in d.co_signed_by:
        if c not in owners.roles:
            p.append(f"{w}: co-signer {c} is not a role in owners.yaml")
        if c == d.decided_by:
            p.append(f"{w}: the decider cannot co-sign their own decision")
    needed = set(f.consult) if f.severity in policy.co_sign_severities else set()
    if "procurement" in f.consult and d.outcome == "accept":
        needed.add("procurement")  # accepting a contract breach needs Procurement's signature
    missing = sorted(needed - set(d.co_signed_by))
    if missing:
        p.append(f"{w}: a {f.severity} change needs co-signature from {', '.join(missing)}")
    if d.date > today:
        p.append(f"{w}: dated {d.date}, which is in the future")
    if d.date < f.detected:
        p.append(f"{w}: dated before the change was detected ({f.detected})")
    if d.expires <= d.date:
        p.append(f"{w}: must expire after the decision date")
    if (d.expires - d.date).days > policy.max_decision_days:
        p.append(f"{w}: lasts more than {policy.max_decision_days} days")
    renewal = vendor.contract.renewal
    if renewal >= d.date and d.expires > renewal:
        p.append(f"{w}: outlives the contract renewal ({renewal}); the renewal reopens it")
    if d.outcome in policy.evidence_required_outcomes and not d.evidence:
        p.append(f"{w}: '{d.outcome}' changes something, so it needs proof (a ticket ID or https link)")
    for e in d.evidence:
        if not EVIDENCE_RE.match(e):
            p.append(f"{w}: evidence {e!r} must be an https link or a ticket ID like CHG-1234")
    if d.outcome == "object":
        if not vendor.contract.right_to_object:
            p.append(f"{w}: the contract gives no right to object; choose renegotiate or exit")
        elif f.objection_deadline and d.date > f.objection_deadline:
            p.append(f"{w}: objected on {d.date}, after the deadline {f.objection_deadline}")
    if len(d.rationale.strip()) < 20:
        p.append(f"{w}: say why in at least a sentence")
    return p


# ---------------------------------------------------------------- tamper-evident chain

GENESIS = "0" * 64


def file_hash(path: Path) -> str:
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _link(prev: str, name: str, fh: str) -> str:
    return hashlib.sha256(f"{prev}|{name}|{fh}".encode()).hexdigest()


def parse_chain(text: str) -> list[tuple[str, str, str]]:
    rows = []
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            link, fh, name = line.split(maxsplit=2)
            rows.append((link, fh, name))
    return rows


def verify_chain(text: str, folder: Path, *, recorded_folder: Path | None = None) -> list[str]:
    """Verify chain links and file contents. Optionally require coverage of an already-recorded baseline."""
    problems, prev = [], GENESIS
    try:
        rows = parse_chain(text)
    except ValueError:
        return ["chain: expected a link hash, file hash and decision filename on each record"]

    names = set()
    for link, fh, name in rows:
        if Path(name).name != name or not name.endswith(".yaml") or name in names:
            return ["chain: expected a unique decision filename in the decisions folder"]
        names.add(name)
        if _link(prev, name, fh) != link:
            problems.append(f"chain: the link for {name} does not match; the chain itself was edited")
        path = Path(folder) / name
        if not path.is_file():
            problems.append(f"chain: {name} was signed and later deleted")
        elif file_hash(path) != fh:
            problems.append(f"chain: {name} was changed after it was signed")
        prev = link
    if recorded_folder is not None:
        expected = {p.name for p in recorded_folder.glob("*.yaml")}
        for name in sorted(expected - names):
            problems.append(f"chain: no entry for previously recorded decision {name}")
    return problems


def append_chain(text: str, folder: Path) -> str:
    rows = parse_chain(text)
    have = {r[2] for r in rows}
    prev = rows[-1][0] if rows else GENESIS
    lines = text.rstrip("\n").splitlines() if text.strip() else [
        "# Append-only record of signed decisions: link, file hash, file. Edited or deleted decisions break it."]
    for f in sorted(Path(folder).glob("*.yaml")):
        if f.name in have:
            continue
        fh = file_hash(f)
        prev = _link(prev, f.name, fh)
        lines.append(f"{prev} {fh} {f.name}")
    return "\n".join(lines) + "\n"
