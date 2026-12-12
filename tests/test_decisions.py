import dataclasses
import datetime as dt
from pathlib import Path

import pytest
import yaml

from vendorwatch import decisions as dec
from vendorwatch.engine import findings, status
from vendorwatch.model import ROOT, InvalidInput

from .conftest import D, END, write

TODAY = D("2026-12-09")


@pytest.fixture
def live(world):
    policy, owners, vendors, snaps = world
    found = {f.id: f for f in findings(vendors, snaps, policy, TODAY)}
    return policy, owners, vendors, found


def decision(**over):
    base = dict(change="V-01-2026-11-16-AIW-01", outcome="object", decided_by="dir-client-services",
                co_signed_by=["privacy", "procurement"], date=TODAY, expires=D("2027-06-09"),
                evidence=["CHG-4101"], rationale="Objected under the contract; the provider may not process our call data.")
    base.update(over)
    return dec.parse_decision(base, "test")


def problems(live, d):
    policy, owners, vendors, found = live
    f = found.get(d.change)
    return dec.check(d, f, vendors.get(f.vendor) if f else None, owners, policy, TODAY)


def test_a_valid_decision_passes(live):
    assert problems(live, decision()) == []


@pytest.mark.parametrize("over,expect", [
    ({"decided_by": "collab-platform"}, "only the vendor's business owner"),
    ({"co_signed_by": ["privacy"]}, "co-signature from procurement"),
    ({"co_signed_by": ["privacy", "procurement", "dir-client-services"]}, "cannot co-sign their own"),
    ({"evidence": []}, "needs proof"),
    ({"evidence": ["see email"]}, "https link or a ticket ID"),
    ({"date": D("2026-12-31")}, "in the future"),
    ({"date": D("2026-11-01")}, "before the change was detected"),
    ({"expires": D("2027-12-31")}, "outlives the contract renewal"),
    ({"expires": TODAY}, "must expire after"),
    ({"rationale": "ok"}, "at least a sentence"),
    ({"change": "V-99-2026-01-01-AIW-01"}, "no change"),
])
def test_bad_decisions_are_refused(live, over, expect):
    assert any(expect in p for p in problems(live, decision(**over))), problems(live, decision(**over))


def test_accepting_a_contract_breach_needs_procurement_even_when_not_high(live):
    policy, owners, vendors, found = live
    f = dataclasses.replace(found["V-01-2026-11-16-AIW-01"], severity="medium")
    d = decision(outcome="accept", co_signed_by=[], evidence=[])
    p = dec.check(d, f, vendors["V-01"], owners, policy, TODAY)
    assert any("procurement" in x for x in p)


def test_objection_after_the_deadline_is_refused(live):
    policy, owners, vendors, found = live
    f = found["V-01-2026-11-16-AIW-01"]
    late = f.objection_deadline + dt.timedelta(days=1)
    p = dec.check(decision(date=late), f, vendors["V-01"], owners, policy, late)
    assert any("after the deadline" in x for x in p)


def test_no_objection_without_a_contractual_right(world):
    policy, owners, vendors, snaps = world
    f = [f for f in findings(vendors, snaps, policy, END) if f.vendor == "V-06" and f.rule == "AIW-04"][0]
    d = dec.parse_decision(dict(change=f.id, outcome="object", decided_by=f.decide, co_signed_by=f.consult,
                                date=f.detected + dt.timedelta(days=2), expires=f.detected + dt.timedelta(days=90),
                                evidence=["CHG-1"], rationale="We object to keeping our data longer than agreed."), "t")
    assert any("no right to object" in x for x in dec.check(d, f, vendors["V-06"], owners, policy, END))


def test_placeholders_and_unknown_fields_are_refused():
    with pytest.raises(InvalidInput, match="placeholder"):
        dec.parse_decision({"change": "x", "outcome": "REPLACE-WITH-accept"}, "t")
    with pytest.raises(InvalidInput, match="unknown field"):
        dec.parse_decision({**dict(change="x", outcome="accept", decided_by="a", date="2026-12-01",
                                   expires="2027-01-01", rationale="long enough rationale here"), "severity": "low"}, "t")
    with pytest.raises(InvalidInput, match="outcome"):
        dec.parse_decision(dict(change="x", outcome="ignore", decided_by="a", date="2026-12-01",
                                expires="2027-01-01", rationale="long enough rationale here"), "t")


def test_file_names_and_re_decisions(tmp_path):
    body = dict(change="V-01-2026-11-16-AIW-01", outcome="accept", decided_by="d", date=D("2026-12-01"),
                expires=D("2027-01-01"), rationale="A sentence that is long enough.")
    write(tmp_path / "V-01-2026-11-16-AIW-01.yaml", yaml.safe_dump(body))
    write(tmp_path / "V-01-2026-11-16-AIW-01--2.yaml", yaml.safe_dump({**body, "date": D("2027-01-05")}))
    write(tmp_path / "wrong-name.yaml", yaml.safe_dump(body))
    out, problems = dec.load_decisions(tmp_path)
    assert [d.date for d in out["V-01-2026-11-16-AIW-01"]] == [D("2026-12-01"), D("2027-01-05")]
    assert any("file name" in p for p in problems)


def test_scenario_decisions_are_all_valid_and_the_latest_counts(world):
    policy, owners, vendors, snaps = world
    ds, problems = dec.load_decisions(ROOT / "scenario" / "decisions")
    assert problems == []
    items = status(findings(vendors, snaps, policy, END), ds, vendors, owners, policy, END)
    assert all(i.problems == [] for i in items)
    assert all(i.state == "decided" for i in items)
    assert sum(1 for i in items if i.objection_missed) == 2  # two owners decided after the window


def test_status_moves_from_open_to_past_due_to_decided(world):
    policy, owners, vendors, snaps = world
    fid = "V-07-2026-11-30-AIW-03"
    f = [f for f in findings(vendors, snaps, policy, TODAY) if f.id == fid][0]
    d = dec.parse_decision(dict(change=fid, outcome="turn_off", decided_by="dir-it", date=D("2027-01-05"),
                                expires=D("2027-06-30"), evidence=["CHG-4102"],
                                rationale="Switched Channel recap off until a pilot is reviewed."), "t")
    for day, state in ((TODAY, "open"), (D("2027-01-02"), "past_due"), (D("2027-01-06"), "decided"), (D("2027-07-01"), "lapsed")):
        item = [i for i in status(findings(vendors, snaps, policy, day), {fid: [d]}, vendors, owners, policy, day) if i.finding.id == fid][0]
        assert item.state == state, (day, item.state)


def test_chain_detects_edits_deletions_and_tampered_links(tmp_path):
    a = write(tmp_path / "A.yaml", "change: A\n")
    write(tmp_path / "B.yaml", "change: B\n")
    chain = dec.append_chain("", tmp_path)
    assert dec.verify_chain(chain, tmp_path) == []
    a.write_text("change: A\noutcome: accept\n")
    assert any("changed after it was signed" in p for p in dec.verify_chain(chain, tmp_path))
    a.write_text("change: A\n")
    (tmp_path / "B.yaml").unlink()
    assert any("deleted" in p for p in dec.verify_chain(chain, tmp_path))
    write(tmp_path / "B.yaml", "change: B\n")
    lines = chain.splitlines()
    lines[1] = "f" * 64 + lines[1][64:]
    assert any("chain itself was edited" in p for p in dec.verify_chain("\n".join(lines), tmp_path))


def test_chain_appends_only_new_decisions(tmp_path):
    write(tmp_path / "A.yaml", "change: A\n")
    first = dec.append_chain("", tmp_path)
    write(tmp_path / "B.yaml", "change: B\n")
    second = dec.append_chain(first, tmp_path)
    assert second.startswith(first) and len(dec.parse_chain(second)) == 2
    assert dec.verify_chain(second, tmp_path) == []


def test_chain_covers_baseline_and_allows_new_proposals(tmp_path):
    base, proposed = tmp_path / "base", tmp_path / "proposed"
    write(base / "A.yaml", "change: A\n")
    write(proposed / "A.yaml", "change: A\n")
    write(proposed / "B.yaml", "change: B\n")
    first = dec.append_chain("", base)
    assert dec.verify_chain(first, proposed, recorded_folder=base) == []
    write(base / "B.yaml", "change: B\n")
    assert dec.verify_chain(first, proposed, recorded_folder=base) == [
        "chain: no entry for previously recorded decision B.yaml"]
