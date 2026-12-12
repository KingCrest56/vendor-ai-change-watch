"""Keep the illustrated CRM closure tied to the actual scenario and renewal behaviour."""
import json
from datetime import date, datetime

from vendorwatch.decisions import load_decisions
from vendorwatch.engine import findings, status
from vendorwatch.model import ROOT


def test_quorum_training_closure_and_renewal(world):
    policy, owners, vendors, snapshots = world
    workpaper = json.loads((ROOT / "docs/evidence/quorum-training.json").read_text())
    decisions, problems = load_decisions(ROOT / "scenario/decisions")
    assert not problems
    vendor = vendors["V-04"]
    found = findings(vendors, snapshots, policy, date(2027, 7, 3))
    finding = next(item for item in found if item.id == workpaper["finding"])
    assert finding.vendor == vendor.id
    assert finding.severity == "high"
    assert workpaper["fictional"] is True
    assert workpaper["setting"] == "use_customer_content_for_model_training"
    records = workpaper["records"]
    history = decisions[finding.id]
    assert len(records) == len(history) == 2
    assert [record["before"]["value"] for record in records] == [True, False]
    for record, decision in zip(records, history):
        assert record["ticket"] in decision.evidence
        assert date.fromisoformat(record["date"]) == decision.date
        assert decision.outcome == "turn_off"
        assert decision.decided_by == vendor.business_owner
        assert set(decision.co_signed_by) == {"privacy", "procurement"}
        assert record["performed_by"] == vendor.technical_owner
        check = record["verification"]
        assert check["reviewer"] in owners.roles
        assert check["reviewer"] != record["performed_by"]
        assert check["tenant"] == workpaper["tenant"]
        assert record["after"]["value"] is check["observed_value"] is False
        times = [datetime.fromisoformat(step["at_utc"].replace("Z", "+00:00"))
                 for step in (record["before"], record["after"], check)]
        assert times[0] < times[1] < times[2]
        assert all(time.date() == decision.date for time in times)

    for day, expected in [("2027-06-30", "decided"), ("2027-07-01", "lapsed"),
                          ("2027-07-03", "decided")]:
        item, = status([finding], decisions, vendors, owners, policy, date.fromisoformat(day))
        assert item.state == expected
        assert not item.problems
