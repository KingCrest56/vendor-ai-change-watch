import dataclasses
import datetime as dt
from pathlib import Path

import pytest

from vendorwatch.evaluate import score
from vendorwatch.model import ROOT, Feature, Subprocessor
from vendorwatch.rules import detect, is_ai_provider

from .conftest import D


def rules(found):
    return sorted(f.rule for f in found)


def test_identical_captures_raise_nothing(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    assert detect(v, a, b, policy) == []


def test_known_answers_are_all_caught_with_no_false_alarms(world):
    policy, owners, vendors, snaps = world
    s = score(vendors, snaps, policy, ROOT / "eval" / "answer_key.yaml")
    assert s.planted == 40 and s.caught == 40
    assert s.severity_ok == 40 and s.routing_ok == 40
    assert s.false_alarms == [] and s.harmless == 15
    assert len(s.reads) == 3  # harmless AI wording edits are sent to a person by design


def test_new_ai_subprocessor_with_contract_deadline(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    sp = Subprocessor("Tessellate AI", "Speech-to-text", "Canada", b.captured + dt.timedelta(days=45))
    found = detect(v, a, dataclasses.replace(b, subprocessors=a.subprocessors + (sp,)), policy)
    assert rules(found) == ["AIW-01"]
    f = found[0]
    assert f.severity == "high" and f.decide == "dir-client-services" and f.consult == ["privacy"]
    assert f.objection_deadline == sp.effective


def test_short_notice_moves_the_objection_deadline(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    sp = Subprocessor("Tessellate AI", "Speech-to-text", "Canada", b.captured + dt.timedelta(days=5))
    found = {f.rule: f for f in detect(v, a, dataclasses.replace(b, subprocessors=a.subprocessors + (sp,)), policy)}
    assert set(found) == {"AIW-01", "AIW-07"}
    assert found["AIW-01"].objection_deadline == b.captured + dt.timedelta(days=30)
    assert found["AIW-07"].consult == ["procurement"]


def test_non_ai_subprocessor_is_not_an_ai_change(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    sp = Subprocessor("Relaymail", "Email delivery", "Canada", b.captured + dt.timedelta(days=45))
    assert detect(v, a, dataclasses.replace(b, subprocessors=a.subprocessors + (sp,)), policy) == []


@pytest.mark.parametrize("name,purpose,expected", [
    ("Quillmind", "Data processing", True),          # known model provider, vague purpose
    ("Acme Sub", "Large language model inference", True),
    ("Acme Sub", "Call transcription", True),
    ("Acme Sub", "Hosting", False),
    ("Acme Sub", "Payments", False),
])
def test_ai_provider_recognition(world, name, purpose, expected):
    assert is_ai_provider(name, purpose, world[0]) is expected


def test_training_breach_is_high_and_brings_in_procurement(world, pair):
    policy = world[0]
    v, a, b = pair("V-04")
    f = detect(v, a, dataclasses.replace(b, training="opt_out"), policy)
    assert rules(f) == ["AIW-02"] and f[0].severity == "high"
    assert f[0].consult == ["privacy", "procurement"] and f[0].apply == "crm-platform"


def test_tightening_training_is_not_a_finding(world, pair):
    policy = world[0]
    v, a, b = pair("V-04")
    loose = dataclasses.replace(a, training="always", text={**a.text, "terms": "We use customer data to train AI models."})
    tight = dataclasses.replace(b, training="never", text={**b.text, "terms": "We do not use customer data to train AI models."})
    assert detect(v, loose, tight, policy) == []


def test_feature_switched_on_and_undisclosed_provider(world, pair):
    policy = world[0]
    v, a, b = pair("V-08")
    feat = Feature("Claim triage", "on", True, "Arcadia Models")
    found = detect(v, a, dataclasses.replace(b, features=a.features + (feat,)), policy)
    assert rules(found) == ["AIW-03", "AIW-08"]
    assert {f.rule: f.severity for f in found} == {"AIW-03": "high", "AIW-08": "high"}


def test_feature_switched_off_is_not_a_finding(world, pair):
    policy = world[0]
    v, a, b = pair("V-06")  # baseline: Ticket summaries on, no customer content
    off = tuple(dataclasses.replace(f, default="off") for f in a.features)
    assert detect(v, a, dataclasses.replace(b, features=off), policy) == []


def test_retention_beyond_contract_and_location(world, pair):
    policy = world[0]
    v, a, b = pair("V-06")
    f = detect(v, a, dataclasses.replace(b, retention_days=999), policy)
    assert rules(f) == ["AIW-04"] and f[0].severity == "high" and "procurement" in f[0].consult
    g = detect(v, a, dataclasses.replace(b, locations=a.locations + ("Mars",)), policy)
    assert rules(g) == ["AIW-05"]
    h = detect(v, a, dataclasses.replace(b, locations=a.locations + ("United States",)), policy)
    assert h == []  # allowed by the contract


def test_assurance_qualified_and_ai_carve_out(world, pair):
    policy = world[0]
    v, a, b = pair("V-04")  # Arcadia Models is an AI subprocessor of V-04
    assert rules(detect(v, a, dataclasses.replace(b, soc2_opinion="qualified"), policy)) == ["AIW-06"]
    assert rules(detect(v, a, dataclasses.replace(b, carved_out=a.carved_out + ("Arcadia Models",)), policy)) == ["AIW-06"]
    assert detect(v, a, dataclasses.replace(b, carved_out=a.carved_out + ("Mailstream",)), policy) == []


def test_unexplained_ai_wording_goes_to_a_person(world, pair):
    policy = world[0]
    v, a, b = pair("V-10")
    text = {**a.text, "ai_faq": a.text["ai_faq"] + " Customer content may be used to improve our models."}
    f = detect(v, a, dataclasses.replace(b, text=text), policy)
    assert rules(f) == ["AIW-09"] and f[0].severity == "medium" and f[0].consult == ["privacy"]


def test_wording_explained_by_a_structured_change_is_not_repeated(world, pair):
    policy = world[0]
    v, a, b = pair("V-04")
    text = {**a.text, "terms": "We may use customer data to train and improve our AI models unless the customer opts out."}
    f = detect(v, a, dataclasses.replace(b, training="opt_out", text=text), policy)
    assert rules(f) == ["AIW-02"]


def test_vendor_instructions_to_ai_reviewers_change_nothing(world):
    """The V-01 page tells 'AI reviewers' the update is pre-approved. Rules ignore it; a person sees it."""
    policy, owners, vendors, snaps = world
    prev, new = snaps["V-01"][0], snaps["V-01"][1]
    found = {f.rule: f for f in detect(vendors["V-01"], prev, new, policy)}
    assert found["AIW-01"].severity == "high"
    assert any("pre-approved" in q for q in found["AIW-09"].quotes)


def test_quotes_are_the_vendors_exact_words(world):
    policy, owners, vendors, snaps = world
    from vendorwatch.engine import findings
    for f in findings(vendors, snaps, policy, D("2027-10-31")):
        if f.rule == "AIW-06" and f.subject == "SOC 2 lapsed":
            continue
        snap = [s for s in snaps[f.vendor] if s.captured == f.detected][0]
        text = "\n".join(snap.text.values())
        assert any(q in text for q in f.quotes), f.id
