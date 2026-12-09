"""Load and validate the vendor register, owners, policy and vendor snapshots.

Every input fails closed: a missing field, a wrong type or an unknown value is an error,
never a silent default. A vendor that leaves a fact out must not look safer for it.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

TIERS = (1, 2, 3)
DATA_CLASSES = ("client_personal", "employee_personal", "health", "confidential", "internal", "public")
CONTRACT_TRAINING = ("prohibited", "opt_in_only", "allowed")
DEFAULTS = ("on", "off")
OPINIONS = ("unqualified", "qualified")
SEVERITIES = ("high", "medium", "low")
PLACEHOLDER = "REPLACE-WITH-"
EVIDENCE_RE = re.compile(r"^(https://\S+|[A-Z][A-Z0-9]+-\d+)$")


class InvalidInput(ValueError):
    pass


def _get(d: dict, key: str, kind, where: str, allowed=None):
    if not isinstance(d, dict) or key not in d:
        raise InvalidInput(f"{where}: '{key}' is required")
    value = d[key]
    kinds = kind if isinstance(kind, tuple) else (kind,)
    if bool not in kinds and isinstance(value, bool) and int in kinds:
        raise InvalidInput(f"{where}: '{key}' must be a number, not true/false")
    if not isinstance(value, kinds):
        raise InvalidInput(f"{where}: '{key}' must be {' or '.join(k.__name__ for k in kinds)}, got {value!r}")
    if allowed is not None and value not in allowed:
        raise InvalidInput(f"{where}: '{key}' must be one of {', '.join(map(str, allowed))}, got {value!r}")
    if isinstance(value, str) and not value.strip():
        raise InvalidInput(f"{where}: '{key}' is empty")
    return value


def _strs(d: dict, key: str, where: str, allowed=None) -> tuple[str, ...]:
    items = _get(d, key, list, where)
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise InvalidInput(f"{where}: every entry of '{key}' must be text")
        if allowed is not None and item not in allowed:
            raise InvalidInput(f"{where}: '{key}' entry {item!r} must be one of {', '.join(allowed)}")
    return tuple(items)


def _date(d: dict, key: str, where: str) -> dt.date:
    value = _get(d, key, (dt.date, str), where)
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise InvalidInput(f"{where}: '{key}' must be a date (YYYY-MM-DD), got {value!r}") from None


def read_yaml(path: Path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# ---------------------------------------------------------------- policy and owners

@dataclass(frozen=True)
class Policy:
    due_days: dict
    object_buffer_days: int
    max_decision_days: int
    evidence_required_outcomes: tuple
    co_sign_severities: tuple
    assurance_max_age_days: int
    personal_data: tuple
    sensitive_data: tuple
    training_order: tuple
    ai_purpose_patterns: tuple
    known_model_providers: tuple
    ai_terms: tuple
    customer_data_terms: tuple
    improvement_terms: tuple
    legal_suffixes: tuple = ()
    reduction_terms: tuple = ()
    condition_terms: tuple = ()
    location_aliases: dict = None
    location_groups: dict = None


OUTCOMES = ("accept", "turn_off", "renegotiate", "object", "exit")


def load_policy(path: Path = ROOT / "policy.yaml") -> Policy:
    raw = read_yaml(path)
    w = "policy.yaml"
    due = _get(raw, "due_days", dict, w)
    for sev in SEVERITIES:
        n = _get(due, sev, int, f"{w} due_days")
        if n <= 0:
            raise InvalidInput(f"{w}: due_days.{sev} must be positive")
    order = _strs(raw, "training_order", w)
    if order != ("never", "opt_in", "opt_out", "always"):
        raise InvalidInput(f"{w}: training_order must be never, opt_in, opt_out, always")
    pats = []
    for key in ("ai_purpose_patterns", "ai_terms", "customer_data_terms", "improvement_terms",
                "reduction_terms", "condition_terms"):
        items = _strs(raw, key, w)
        for p in items:
            try:
                re.compile(p)
            except re.error as e:
                raise InvalidInput(f"{w}: bad pattern in {key}: {p!r} ({e})") from None
        pats.append(items)
    return Policy(
        due_days={s: due[s] for s in SEVERITIES},
        object_buffer_days=_get(raw, "object_buffer_days", int, w),
        max_decision_days=_get(raw, "max_decision_days", int, w),
        evidence_required_outcomes=_strs(raw, "evidence_required_outcomes", w, OUTCOMES),
        co_sign_severities=_strs(raw, "co_sign_severities", w, SEVERITIES),
        assurance_max_age_days=_get(raw, "assurance_max_age_days", int, w),
        personal_data=_strs(raw, "personal_data", w, DATA_CLASSES),
        sensitive_data=_strs(raw, "sensitive_data", w, DATA_CLASSES),
        training_order=order,
        ai_purpose_patterns=pats[0],
        known_model_providers=_strs(raw, "known_model_providers", w),
        ai_terms=pats[1],
        customer_data_terms=pats[2],
        improvement_terms=pats[3],
        legal_suffixes=tuple(x.lower() for x in _strs(raw, "legal_suffixes", w)),
        reduction_terms=pats[4],
        condition_terms=pats[5],
        location_aliases={str(k): _require_text(v, f"{w} location_aliases.{k}") for k, v in _get(raw, "location_aliases", dict, w).items()},
        location_groups={str(k): tuple(_strs({"m": v}, "m", f"{w} location_groups.{k}")) for k, v in _get(raw, "location_groups", dict, w).items()},
    )


def _require_text(v, where: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise InvalidInput(f"{where}: must be text")
    return v


@dataclass(frozen=True)
class Owners:
    roles: dict  # role key -> dict(name, title, github, servicenow_group)
    consult_roles: tuple


def load_owners(path: Path = ROOT / "owners.yaml") -> Owners:
    raw = read_yaml(path)
    roles = _get(raw, "roles", dict, "owners.yaml")
    for key, r in roles.items():
        for f in ("name", "title", "github", "servicenow_group"):
            _get(r, f, str, f"owners.yaml {key}")
        extra = set(r) - {"name", "title", "github", "servicenow_group"}
        if extra:
            raise InvalidInput(f"owners.yaml {key}: unknown field(s) {', '.join(sorted(map(str, extra)))}; quote values that contain commas")
    consult = _strs(raw, "consult_roles", "owners.yaml")
    for c in consult:
        if c not in roles:
            raise InvalidInput(f"owners.yaml: consult role {c!r} is not defined")
    return Owners(roles=roles, consult_roles=consult)


# ---------------------------------------------------------------- vendor register

@dataclass(frozen=True)
class Contract:
    notice_days: int
    right_to_object: bool
    ai_training: str
    max_retention_days: int
    allowed_locations: tuple
    renewal: dt.date


@dataclass(frozen=True)
class Vendor:
    id: str
    name: str
    service: str
    tier: int
    data: tuple
    processes: tuple
    business_owner: str
    technical_owner: str
    contract: Contract


VENDOR_ID = re.compile(r"^V-\d{2}$")


def load_register(path: Path, owners: Owners) -> dict[str, Vendor]:
    raw = read_yaml(path)
    vendors = {}
    for i, v in enumerate(_get(raw, "vendors", list, "register")):
        vid = _get(v, "id", str, f"register vendor #{i + 1}")
        w = f"register {vid}"
        if not VENDOR_ID.match(vid):
            raise InvalidInput(f"{w}: id must look like V-01")
        if vid in vendors:
            raise InvalidInput(f"{w}: duplicate id")
        own = _get(v, "owners", dict, w)
        business = _get(own, "business", str, w)
        technical = _get(own, "technical", str, w)
        for role in (business, technical):
            if role not in owners.roles:
                raise InvalidInput(f"{w}: owner role {role!r} is not in owners.yaml")
        if business in owners.consult_roles:
            raise InvalidInput(f"{w}: a consulted role cannot be the business owner")
        c = _get(v, "contract", dict, w)
        cw = f"{w} contract"
        contract = Contract(
            notice_days=_get(c, "subprocessor_notice_days", int, cw),
            right_to_object=_get(c, "right_to_object", bool, cw),
            ai_training=_get(c, "ai_training_on_our_data", str, cw, CONTRACT_TRAINING),
            max_retention_days=_get(c, "max_retention_days", int, cw),
            allowed_locations=_strs(c, "allowed_locations", cw),
            renewal=_date(c, "renewal", cw),
        )
        vendors[vid] = Vendor(
            id=vid,
            name=_get(v, "name", str, w),
            service=_get(v, "service", str, w),
            tier=_get(v, "tier", int, w, TIERS),
            data=_strs(v, "data", w, DATA_CLASSES),
            processes=_strs(v, "processes", w),
            business_owner=business,
            technical_owner=technical,
            contract=contract,
        )
    return vendors


# ---------------------------------------------------------------- snapshots

@dataclass(frozen=True)
class Subprocessor:
    name: str
    purpose: str
    location: str
    effective: dt.date


@dataclass(frozen=True)
class Feature:
    name: str
    default: str
    customer_content: bool
    model_provider: str


@dataclass(frozen=True)
class Snapshot:
    vendor: str
    captured: dt.date
    subprocessors: tuple
    features: tuple
    training: str
    retention_days: int
    locations: tuple
    soc2_period_end: dt.date
    soc2_opinion: str
    carved_out: tuple
    text: dict
    path: str = ""


def parse_snapshot(raw: dict, where: str, training_order=("never", "opt_in", "opt_out", "always")) -> Snapshot:
    if not isinstance(raw, dict):
        raise InvalidInput(f"{where}: must be a mapping")
    known = {"vendor", "captured", "subprocessors", "ai_features", "terms", "assurance", "text", "source"}
    extra = set(raw) - known
    if extra:
        raise InvalidInput(f"{where}: unknown field(s) {', '.join(sorted(extra))}")
    subs = []
    names = set()
    for j, s in enumerate(_get(raw, "subprocessors", list, where)):
        sw = f"{where} subprocessor #{j + 1}"
        sp = Subprocessor(
            name=_get(s, "name", str, sw),
            purpose=_get(s, "purpose", str, sw),
            location=_get(s, "location", str, sw),
            effective=_date(s, "effective", sw),
        )
        if sp.name.lower() in names:
            raise InvalidInput(f"{sw}: duplicate subprocessor {sp.name!r}")
        names.add(sp.name.lower())
        subs.append(sp)
    feats = []
    fnames = set()
    for j, f in enumerate(_get(raw, "ai_features", list, where)):
        fw = f"{where} ai_feature #{j + 1}"
        if isinstance(f, dict) and isinstance(f.get("default"), bool):
            raise InvalidInput(f"{fw}: write default as 'on' or 'off' in quotes; YAML reads a bare on/off as true/false")
        ft = Feature(
            name=_get(f, "name", str, fw),
            default=_get(f, "default", str, fw, DEFAULTS),
            customer_content=_get(f, "customer_content", bool, fw),
            model_provider=_get(f, "model_provider", str, fw),
        )
        if ft.name.lower() in fnames:
            raise InvalidInput(f"{fw}: duplicate feature {ft.name!r}")
        fnames.add(ft.name.lower())
        feats.append(ft)
    terms = _get(raw, "terms", dict, where)
    tw = f"{where} terms"
    retention = _get(terms, "retention_days", int, tw)
    if retention < 0:
        raise InvalidInput(f"{tw}: retention_days cannot be negative")
    a = _get(raw, "assurance", dict, where)
    aw = f"{where} assurance"
    text = _get(raw, "text", dict, where)
    for k, val in text.items():
        if not isinstance(val, str):
            raise InvalidInput(f"{where} text.{k}: must be text")
    return Snapshot(
        vendor=_get(raw, "vendor", str, where),
        captured=_date(raw, "captured", where),
        subprocessors=tuple(subs),
        features=tuple(feats),
        training=_get(terms, "ai_training", str, tw, training_order),
        retention_days=retention,
        locations=_strs(terms, "locations", tw),
        soc2_period_end=_date(a, "soc2_period_end", aw),
        soc2_opinion=_get(a, "soc2_opinion", str, aw, OPINIONS),
        carved_out=_strs(a, "carved_out", aw),
        text=dict(text),
    )


def load_snapshots(folder: Path, vendors: dict[str, Vendor]) -> dict[str, list[Snapshot]]:
    out: dict[str, list[Snapshot]] = {}
    for vdir in sorted(p for p in Path(folder).iterdir() if p.is_dir()):
        if vdir.name not in vendors:
            raise InvalidInput(f"snapshots/{vdir.name}: vendor is not in the register")
        snaps = []
        for f in sorted(vdir.glob("*.yaml")):
            where = f"snapshots/{vdir.name}/{f.name}"
            snap = parse_snapshot(read_yaml(f), where)
            if snap.vendor != vdir.name:
                raise InvalidInput(f"{where}: vendor {snap.vendor} does not match its folder")
            if f.stem != snap.captured.isoformat():
                raise InvalidInput(f"{where}: file name must be the captured date")
            snaps.append(Snapshot(**{**snap.__dict__, "path": where}))
        out[vdir.name] = snaps
    for vid in vendors:
        if not out.get(vid):
            raise InvalidInput(f"vendor {vid} has no snapshots: a vendor nobody watches is a gap")
    return out


def load_all(root: Path = ROOT, config: Path | None = None):
    """Policy and owners come from `config` (default: root); vendors and snapshots from root."""
    config = config or root
    policy = load_policy(config / "policy.yaml")
    owners = load_owners(config / "owners.yaml")
    vendors = load_register(root / "vendors" / "register.yaml", owners)
    snaps = load_snapshots(root / "snapshots", vendors)
    return policy, owners, vendors, snaps
