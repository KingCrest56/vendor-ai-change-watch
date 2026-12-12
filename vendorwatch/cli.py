"""vendorwatch: catch AI changes in vendors you already approved; route each one to a person."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from . import decisions as dec
from .engine import findings, status, unknown_decisions
from .evaluate import markdown as eval_md, score
from .explain import client_from_env, explain
from .model import ROOT, InvalidInput, load_all
from .report import decision_template, export_csv, issue_body, issue_title, monthly, weekly


def _date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def _load(args):
    root = Path(args.root)
    return load_all(root, Path(args.config) if args.config else None)


def _items(args, as_of):
    policy, owners, vendors, snaps = _load(args)
    decisions, problems = dec.load_decisions(Path(args.decisions))
    found = findings(vendors, snaps, policy, as_of)
    return policy, owners, vendors, snaps, decisions, problems, found, status(found, decisions, vendors, owners, policy, as_of)


def cmd_watch(args) -> int:
    from .selftest import run as selftest
    as_of = args.as_of
    policy, owners, vendors, snaps, decisions, problems, found, items = _items(args, as_of)
    caught, total, misses = selftest(vendors, snaps, policy, as_of)
    client = client_from_env() if args.explain and not misses else None
    captures = {(snap.vendor, snap.captured): snap for history in snaps.values() for snap in history}
    rows = []
    for i in items:
        f = i.finding
        snap = captures[(f.vendor, f.source_capture)]
        note, source, rejected = explain(f, list(snap.text.values()), client) if i.open else ("", "", [])
        rows.append({"id": f.id, "vendor": f.vendor, "vendor_name": vendors[f.vendor].name, "rule": f.rule,
                     "severity": f.severity, "subject": f.subject, "detected": str(f.detected), "due": str(f.due),
                     "source_capture": snap.path,
                     "objection_deadline": str(f.objection_deadline or ""), "decides": f.decide,
                     "consult": f.consult, "state": i.state, "open": i.open, "note_source": source,
                     "note_rejected": rejected, "title": issue_title(i, vendors[f.vendor])})
        if args.issues and i.open:
            out = Path(args.issues)
            out.mkdir(parents=True, exist_ok=True)
            compare = f"{args.compare_base}decision/{f.id}?expand=1" if args.compare_base else None
            (out / f"{f.id}.md").write_text(issue_body(i, vendors[f.vendor], owners, note, source, compare), encoding="utf-8")
            import yaml
            (out / f"{f.id}.decision.yaml").write_text(
                "# Fill in every REPLACE-WITH- value, then merge. The decision check refuses placeholders.\n" +
                yaml.safe_dump(decision_template(i, vendors[f.vendor]), sort_keys=False, width=200), encoding="utf-8")
    summary = weekly(items, vendors, owners, as_of, (caught, total))
    if args.md:
        Path(args.md).write_text(summary + "\n", encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps({"as_of": str(as_of), "selftest": [caught, total], "items": rows}, indent=2),
                                   encoding="utf-8")
    if args.csv:
        export_csv(items, vendors, Path(args.csv))
    print(summary)
    if misses:
        print("\nSELF-TEST FAILED:\n" + "\n".join(misses), file=sys.stderr)
        return 2
    return 0


def cmd_gate(args) -> int:
    """Check every recorded decision. Run on each pull request that touches decisions/."""
    as_of = args.as_of
    policy, owners, vendors, snaps, decisions, problems, found, items = _items(args, as_of)
    by_id = {f.id: f for f in found}
    for cid, ds in sorted(decisions.items()):
        for d in ds:
            f = by_id.get(cid)
            problems += dec.check(d, f, vendors.get(f.vendor) if f else None, owners, policy, as_of)
    if args.chain:
        chain = Path(args.chain)
        if chain.is_file():
            problems += dec.verify_chain(chain.read_text(encoding="utf-8"), Path(args.decisions),
                                         recorded_folder=Path(args.root) / "decisions")
        else:
            problems.append("decision chain unavailable for verification")
    if problems:
        print("Decision check failed:\n" + "\n".join(f"- {p}" for p in problems))
        return 1
    n = sum(len(ds) for ds in decisions.values())
    print(f"Decision check passed: {n} decision(s) valid as of {as_of}.")
    return 0


def cmd_chain(args) -> int:
    path = Path(args.chain)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if args.action == "verify":
        if not path.is_file():
            print("Decision chain unavailable for verification.")
            return 1
        problems = dec.verify_chain(text, Path(args.decisions), recorded_folder=Path(args.decisions))
        print("\n".join(problems) if problems else "Decision chain intact.")
        return 1 if problems else 0
    problems = dec.verify_chain(text, Path(args.decisions))
    if problems:
        print("Refusing to append to a broken chain:\n" + "\n".join(problems))
        return 1
    path.write_text(dec.append_chain(text, Path(args.decisions)), encoding="utf-8")
    print(f"Chain now holds {len(dec.parse_chain(path.read_text(encoding='utf-8')))} decision(s).")
    return 0


def cmd_eval(args) -> int:
    policy, owners, vendors, snaps = _load(args)
    s = score(vendors, snaps, policy, Path(args.key))
    text = eval_md(s, args.title)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if s.perfect or args.report_only else 1


def cmd_selftest(args) -> int:
    from .selftest import run
    policy, owners, vendors, snaps = _load(args)
    caught, total, misses = run(vendors, snaps, policy, args.as_of)
    print(f"Self-test: {caught} of {total} planted AI changes caught.")
    for m in misses:
        print(f"- {m}")
    return 0 if caught == total else 1


def cmd_simulate(args) -> int:
    from .simulate import write
    policy, owners, vendors, snaps = _load(args)
    s = write(Path(args.root), vendors, snaps, policy, owners, Path(args.out), Path(args.reports) if args.reports else None)
    print(json.dumps(s, indent=2))
    return 0


def cmd_report(args) -> int:
    from .selftest import run
    policy, owners, vendors, snaps, decisions, problems, found, items = _items(args, args.as_of)
    text, _ = monthly(args.month, items, None, vendors, owners, snaps, args.as_of, run(vendors, snaps, policy, args.as_of)[:2])
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


def cmd_servicenow(args) -> int:
    from .servicenow import from_env
    sn = from_env()
    if sn is None:
        print("ServiceNow not configured (no SERVICENOW_INSTANCE); skipping.")
        return 0
    policy, owners, vendors, snaps, decisions, problems, found, items = _items(args, args.as_of)
    counts: dict[str, int] = {}
    for i in items:
        f = i.finding
        result, _ = sn.upsert(i, vendors[f.vendor], owners, f"{f.title}: {f.before} → {f.after}. {f.why}")
        counts[result] = counts.get(result, 0) + 1
    print("ServiceNow: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vendorwatch", description=__doc__)
    ap.add_argument("--root", default=str(ROOT), help="folder with vendors/ and snapshots/")
    ap.add_argument("--config", default=None, help="folder with policy.yaml and owners.yaml (default: --root)")
    ap.add_argument("--decisions", default=str(ROOT / "decisions"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    today = dt.date.today()

    w = sub.add_parser("watch", help="detect changes, check decisions, write the weekly view")
    w.add_argument("--as-of", type=_date, default=today)
    w.add_argument("--json"), w.add_argument("--md"), w.add_argument("--csv")
    w.add_argument("--issues", help="write one issue body and one decision template per open change here")
    w.add_argument("--compare-base", help="e.g. https://github.com/owner/repo/compare/main...")
    w.add_argument("--explain", action="store_true", help="add an AI note if ANTHROPIC_API_KEY is set (checked, optional)")
    w.set_defaults(fn=cmd_watch)

    g = sub.add_parser("gate", help="refuse invalid decisions (run on pull requests)")
    g.add_argument("--as-of", type=_date, default=today)
    g.add_argument("--chain", help="decision chain file to verify as well")
    g.set_defaults(fn=cmd_gate)

    c = sub.add_parser("chain", help="verify or extend the tamper-evident decision chain")
    c.add_argument("action", choices=["verify", "append"])
    c.add_argument("--chain", required=True)
    c.set_defaults(fn=cmd_chain)

    e = sub.add_parser("eval", help="score the rules against an answer key")
    e.add_argument("--key", default=str(ROOT / "eval" / "answer_key.yaml"))
    e.add_argument("--title", default="Known answers")
    e.add_argument("--out")
    e.add_argument("--report-only", action="store_true", help="never fail; for blind sets")
    e.set_defaults(fn=cmd_eval)

    s = sub.add_parser("selftest", help="plant every kind of AI change and check each is caught")
    s.add_argument("--as-of", type=_date, default=today)
    s.set_defaults(fn=cmd_selftest)

    m = sub.add_parser("simulate", help="run the fictional year and write the monthly reports")
    m.add_argument("--out", default=str(ROOT / "docs" / "simulation.md"))
    m.add_argument("--reports", default=str(ROOT / "docs" / "reports"))
    m.set_defaults(fn=cmd_simulate)

    r = sub.add_parser("report", help="one month's page for executives")
    r.add_argument("--month", required=True)
    r.add_argument("--as-of", type=_date, required=True)
    r.add_argument("--out")
    r.set_defaults(fn=cmd_report)

    n = sub.add_parser("servicenow", help="create or update one ServiceNow task per change")
    n.add_argument("--as-of", type=_date, default=today)
    n.set_defaults(fn=cmd_servicenow)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except InvalidInput as e:
        print(f"Invalid input: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
