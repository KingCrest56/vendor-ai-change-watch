"""Fixes made after the independent blind review (docs/independent-review.md).

Each test uses the repository's own scenario, not the blind set, so it checks the general behaviour
rather than the reviewer's exact cases.
"""
import dataclasses
import datetime as dt

import pytest

from vendorwatch.model import Feature, Subprocessor
from vendorwatch.rules import allowed_loc, assurance_lapses, canon_name, detect, is_ai_provider


def rules(found):
    return sorted(f.rule for f in found)


def with_text(snap, **sections):
    text = dict(snap.text)
    for k, v in sections.items():
        text[k] = (text.get(k, "") + " " + v).strip()
    return dataclasses.replace(snap, text=text)


# (a) provider names are compared without legal suffixes or punctuation

@pytest.mark.parametrize("name,expected", [
    ("Cohere Inc.", True),
    ("Aleph Alpha GmbH", True),
    ("Deepgram, Inc.", True),
    ("OpenAir Events Ltd", False),     # contains "openai" as letters, but is not OpenAI
    ("Gemini Print & Mail", False),    # shares a word with a model family, but is a printer
])
def test_provider_names_ignore_legal_suffixes(world, name, expected):
    assert is_ai_provider(name, "Document processing", world[0]) is expected


def test_suffix_is_not_stripped_when_it_is_the_whole_name(world):
    assert canon_name("Co.", world[0]) == "co"


def test_feature_provider_matches_listed_company_with_suffix(world, pair):
    policy = world[0]
    v, a, b = pair("V-02")
    listed = Subprocessor("Cohere Inc.", "Document field extraction API", "United States", a.captured)
    a2 = dataclasses.replace(a, subprocessors=a.subprocessors + (listed,),
                             features=(Feature("Invoice capture", "on", True, "in-house"),))
    b2 = dataclasses.replace(b, subprocessors=a2.subprocessors,
                             features=(Feature("Invoice capture", "on", True, "Cohere"),))
    f = [x for x in detect(v, a2, b2, policy) if x.rule == "AIW-08"]
    assert len(f) == 1 and "procurement" not in f[0].consult   # listed, so not the undisclosed case


# (b) AI described in other words

@pytest.mark.parametrize("purpose,expected", [
    ("Voice-to-text for meeting recordings", True),
    ("Fraud scoring with neural networks", True),
    ("Deep learning image tagging", True),
    ("Paper invoice scanning", False),
    ("Statement printing", False),
])
def test_ai_purpose_in_other_words(world, purpose, expected):
    assert is_ai_provider("Acme Sub", purpose, world[0]) is expected


# (c) an existing AI subprocessor's effective date pulled forward is a notice problem

def test_effective_date_pulled_forward_raises_short_notice(world, pair):
    policy = world[0]
    v, a, b = pair("V-05")          # 14 days' notice
    seen = a.captured
    sp = Subprocessor("Ferrite Compute", "GPU inference hosting", "Canada", seen + dt.timedelta(days=28))
    a2 = dataclasses.replace(a, subprocessors=a.subprocessors + (sp,))
    moved = dataclasses.replace(sp, effective=seen + dt.timedelta(days=9))
    b2 = dataclasses.replace(b, subprocessors=a.subprocessors + (moved,))
    found = detect(v, a2, b2, policy, {"ferrite compute": seen})
    assert rules(found) == ["AIW-07"]
    assert found[0].consult == ["procurement"]
    # moved later, or still inside the notice period: nothing
    later = dataclasses.replace(b, subprocessors=a.subprocessors + (dataclasses.replace(sp, effective=seen + dt.timedelta(days=20)),))
    assert detect(v, a2, later, policy, {"ferrite compute": seen}) == []


# (d) an existing subprocessor re-described as an AI provider

def test_existing_subprocessor_redescribed_as_ai(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    plain = Subprocessor("Heron Data", "Backup monitoring", "Canada", a.captured)
    a2 = dataclasses.replace(a, subprocessors=a.subprocessors + (plain,))
    ai = dataclasses.replace(plain, purpose="Backup monitoring and generative AI search over files",
                             effective=b.captured + dt.timedelta(days=35))
    b2 = dataclasses.replace(b, subprocessors=a.subprocessors + (ai,))
    found = detect(v, a2, b2, policy)
    assert rules(found) == ["AIW-01"]          # 35 days >= 30, so no AIW-07
    assert found[0].before.startswith("listed for")


# (e) a report that went stale and was renewed late still counts

def test_lapse_is_found_over_history_even_after_renewal(world):
    policy, _, vendors, snaps = world
    v = vendors["V-01"]
    base = snaps["V-01"][0]
    end = base.soc2_period_end
    stale = end + dt.timedelta(days=policy.assurance_max_age_days + 1)
    renewed = dataclasses.replace(base, captured=stale + dt.timedelta(days=60),
                                  soc2_period_end=stale + dt.timedelta(days=30))
    found = assurance_lapses(v, [base, renewed], renewed.captured, policy)
    assert [f.detected for f in found] == [stale]
    on_time = dataclasses.replace(renewed, captured=stale)
    assert assurance_lapses(v, [base, on_time], on_time.captured, policy) == []
    assert assurance_lapses(v, [base], stale - dt.timedelta(days=1), policy) == []


# (f) location spellings and groups

@pytest.mark.parametrize("loc,allowed,expected", [
    ("USA", ("United States",), True),
    ("U.S.", ("United States",), True),
    ("Ireland", ("Canada", "European Union"), True),
    ("United Kingdom", ("Canada", "European Union"), False),
    ("Germany", ("Canada", "United States"), False),
])
def test_location_aliases_and_groups(world, loc, allowed, expected):
    assert allowed_loc(loc, allowed, world[0]) is expected


def test_respelled_location_is_not_a_new_location(world, pair):
    policy = world[0]
    v, a, b = pair("V-02")
    a2 = dataclasses.replace(a, locations=("Canada", "United States"))
    b2 = dataclasses.replace(b, locations=("Canada", "USA"))
    assert detect(v, a2, b2, policy) == []


# (g) the wording rule: fewer collisions, wider meaning

@pytest.mark.parametrize("sentence", [
    "Our pricing models now include a monthly option.",
    "Every engineer takes yearly secure development training.",
    "All staff complete annual privacy training.",
])
def test_non_ai_models_and_training_raise_nothing(world, pair, sentence):
    v, a, b = pair("V-01")
    assert detect(v, a, with_text(b, terms=sentence), world[0]) == []


def test_training_on_content_in_other_words_is_medium(world, pair):
    v, a, b = pair("V-01")
    s = "Files and other content you upload may be used to fine-tune the large language system behind search."
    f = detect(v, a, with_text(b, terms=s), world[0])
    assert rules(f) == ["AIW-09"] and f[0].severity == "medium" and f[0].consult == ["privacy"]


def test_model_training_wording_counts(world, pair):
    v, a, b = pair("V-01")
    s = "Customer records may be used for model training unless an administrator opts out."
    f = detect(v, a, with_text(b, terms=s), world[0])
    assert rules(f) == ["AIW-09"] and f[0].severity == "medium"


def test_training_change_explains_an_improve_our_models_sentence(world, pair):
    v, a, b = pair("V-05")
    s = "Customer chats may help us improve our models unless you opt out."
    found = detect(v, a, with_text(dataclasses.replace(b, training="opt_out"), terms=s), world[0])
    assert rules(found) == ["AIW-02"]


def test_good_news_explained_by_a_reduction_is_not_raised(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    a2 = dataclasses.replace(a, features=(Feature("Draft helper", "off", True, "in-house"),))
    b2 = with_text(dataclasses.replace(b, features=()), ai_features="AI models are no longer used to read your documents.")
    assert detect(v, a2, b2, policy) == []
    # the same sentence with a condition is still read by a person
    b3 = with_text(dataclasses.replace(b, features=()),
                   ai_features="AI models are no longer used to read your documents unless you opt in.")
    assert rules(detect(v, a2, b3, policy)) == ["AIW-09"]


def test_short_feature_name_explains_a_plain_sentence(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    a2 = dataclasses.replace(a, features=(Feature("Ticket triage", "on", True, "in-house"),))
    b2 = with_text(dataclasses.replace(b, features=(Feature("Ticket triage", "off", True, "in-house"),)),
                   ai_faq="An admin can turn the machine learning triage back on at any time.")
    assert detect(v, a2, b2, policy) == []


def test_unrelated_change_does_not_hide_training_on_your_data(world, pair):
    policy = world[0]
    v, a, b = pair("V-01")
    feat = Feature("Expense Q&A", "off", False, "in-house")
    b2 = with_text(dataclasses.replace(b, features=a.features + (feat,)),
                   terms="We may use your data, including expense receipts, to improve our models.")
    found = detect(v, a, b2, policy)
    assert "AIW-09" in rules(found)
    assert [f for f in found if f.rule == "AIW-09"][0].severity == "medium"


def test_blind_set_after_fixes(world):
    """The reviewer's set, re-run after the fixes. It is no longer blind: see docs/independent-review.md."""
    from vendorwatch.evaluate import score
    from vendorwatch.model import ROOT, load_all
    policy, _, _, _ = world
    _, _, vendors, snaps = load_all(ROOT / "eval" / "blind", config=ROOT)
    s = score(vendors, snaps, policy, ROOT / "eval" / "blind" / "answer_key.yaml")
    assert (s.planted, s.caught, s.severity_ok) == (38, 38, 38)
    assert s.false_alarms == [] and s.harmless == 14
    # the two routing differences are the co-sign reading the reviewer flagged (A1): TPRM is consulted
    assert s.routing_ok == 36 and all("AIW-06" in w and "['tprm']" in w for w in s.wrong_routing)
