import copy
import dataclasses
import datetime as dt
import json
import shutil
from pathlib import Path

import pytest
import yaml

from vendorwatch import selftest as st
from vendorwatch.cli import main
from vendorwatch.model import ROOT, InvalidInput, load_owners, parse_snapshot
from vendorwatch.simulate import write

from .conftest import D, write as write_file

RAW = yaml.safe_load((ROOT / "snapshots" / "V-01" / "2026-10-05.yaml").read_text())


@pytest.mark.parametrize("mutate,expect", [
    (lambda r: r["terms"].pop("ai_training"), "'ai_training' is required"),
    (lambda r: r["terms"].update(ai_training="sometimes"), "must be one of"),
    (lambda r: r["terms"].update(retention_days="30"), "must be int"),
    (lambda r: r["terms"].update(retention_days=True), "not true/false"),
    (lambda r: r["ai_features"][0].update(default=False), "in quotes"),
    (lambda r: r["ai_features"][0].update(customer_content="yes"), "must be bool"),
    (lambda r: r.update(severity="low"), "unknown field"),
    (lambda r: r["subprocessors"].append(dict(r["subprocessors"][0])), "duplicate subprocessor"),
    (lambda r: r["assurance"].update(soc2_period_end="last year"), "must be a date"),
])
def test_captures_fail_closed(mutate, expect):
    raw = copy.deepcopy(RAW)
    mutate(raw)
    with pytest.raises(InvalidInput, match=expect):
        parse_snapshot(raw, "test")


def test_owner_titles_with_commas_must_be_quoted(tmp_path):
    p = write_file(tmp_path / "owners.yaml", "roles:\n  a: {name: A, title: Director, Sales, github: x, servicenow_group: g}\n"
                                             "consult_roles: []\n")
    with pytest.raises(InvalidInput, match="quote values"):
        load_owners(p)


def test_a_vendor_without_captures_is_a_gap(tmp_path):
    shutil.copytree(ROOT / "vendors", tmp_path / "vendors")
    shutil.copytree(ROOT / "snapshots", tmp_path / "snapshots")
    shutil.rmtree(tmp_path / "snapshots" / "V-15")
    assert main(["--root", str(tmp_path), "--config", str(ROOT), "selftest"]) == 3


def test_selftest_catches_every_planted_change_on_every_capture_date(world):
    policy, owners, vendors, snaps = world
    for day in (D("2026-10-05"), D("2026-12-09"), D("2027-06-01"), D("2027-10-31")):
        caught, total, misses = st.run(vendors, snaps, policy, day)
        assert caught == total == 149 and misses == []


def test_selftest_reports_a_broken_rule(world, monkeypatch):
    policy, owners, vendors, snaps = world
    from vendorwatch import rules
    broken = dataclasses.replace(policy, ai_purpose_patterns=(), known_model_providers=())
    caught, total, misses = st.run(vendors, snaps, broken, D("2026-12-09"))
    assert caught < total and any("AIW-01" in m for m in misses)


def test_watch_writes_issues_and_templates(tmp_path, capsys):
    empty = tmp_path / "no-decisions"
    empty.mkdir()
    rc = main(["--decisions", str(empty), "watch", "--as-of", "2026-12-09", "--issues", str(tmp_path), "--json", str(tmp_path / "f.json"),
               "--csv", str(tmp_path / "csv"), "--compare-base", "https://github.com/o/r/compare/main..."])
    assert rc == 0
    bodies = sorted(tmp_path.glob("*.md"))
    assert len(bodies) == 4
    text = (tmp_path / "V-01-2026-11-16-AIW-01.md").read_text()
    assert "<!-- vendorwatch:V-01-2026-11-16-AIW-01 -->" in text and "compare/main...decision/V-01-2026-11-16-AIW-01" in text
    tmpl = yaml.safe_load((tmp_path / "V-01-2026-11-16-AIW-01.decision.yaml").read_text())
    assert tmpl["decided_by"] == "dir-client-services" and tmpl["co_signed_by"] == ["privacy", "procurement"]
    assert (tmp_path / "csv" / "changes.csv").read_text().count("\n") == 5
    assert "149 of 149" in capsys.readouterr().out


def test_a_later_week_keeps_the_original_evidence_capture(tmp_path):
    out = tmp_path / "watch.json"
    assert main(["--decisions", str(tmp_path), "watch", "--as-of", "2027-10-31",
                 "--issues", str(tmp_path), "--json", str(out)]) == 0
    rows = {row["id"]: row for row in json.loads(out.read_text())["items"]}
    lumen = rows["V-01-2026-11-16-AIW-01"]
    assert lumen["source_capture"] == "snapshots/V-01/2026-11-16.yaml"
    assert lumen["source_capture"] in (tmp_path / (lumen["id"] + ".md")).read_text()
    lapse = rows["V-14-2027-09-29-AIW-06"]
    assert lapse["source_capture"] < "snapshots/V-14/2027-09-29.yaml"
    assert (ROOT / lapse["source_capture"]).is_file()


def test_failed_selftest_suppresses_model_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "run", lambda *args: (148, 149, ["synthetic miss"]))
    monkeypatch.setattr("vendorwatch.cli.client_from_env", lambda: pytest.fail("Unexpected model client"))
    out = tmp_path / "failed.json"
    assert main(["--decisions", str(tmp_path), "watch", "--as-of", "2026-12-09",
                 "--explain", "--json", str(out)]) == 2
    assert {item["note_source"] for item in json.loads(out.read_text())["items"]} == {"template"}


def test_explicit_chain_must_cover_recorded_decisions(tmp_path, capsys):
    chain = tmp_path / "history.txt"
    args = ["gate", "--as-of", "2026-12-09", "--chain", str(chain)]
    assert main(args) == 1
    assert "unavailable" in capsys.readouterr().out
    chain.write_text("# empty history\n")
    assert main(args) == 1
    assert "no entry for previously recorded decision" in capsys.readouterr().out


def test_gate_passes_clean_and_fails_on_a_bad_decision(tmp_path):
    assert main(["--decisions", str(tmp_path), "gate", "--as-of", "2026-12-09"]) == 0
    write_file(tmp_path / "V-07-2026-11-30-AIW-03.yaml", yaml.safe_dump(dict(
        change="V-07-2026-11-30-AIW-03", outcome="turn_off", decided_by="collab-platform", date="2026-12-09",
        expires="2027-06-09", evidence=[], rationale="Switched it off for now while we review.")))
    assert main(["--decisions", str(tmp_path), "gate", "--as-of", "2026-12-09"]) == 1


def test_published_reports_match_the_code(tmp_path, world):
    """docs/ must be exactly what the code produces, so nothing in it is typed by hand."""
    policy, owners, vendors, snaps = world
    write(ROOT, vendors, snaps, policy, owners, tmp_path / "simulation.md", tmp_path / "reports")
    assert (tmp_path / "simulation.md").read_text() == (ROOT / "docs" / "simulation.md").read_text()
    for f in (tmp_path / "reports").glob("*.md"):
        assert f.read_text() == (ROOT / "docs" / "reports" / f.name).read_text(), f.name


def test_scenario_files_match_the_generator(tmp_path):
    """The fictional year is generated; editing a capture by hand would break this."""
    import subprocess
    import sys
    work = tmp_path / "repo"
    shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "out", "*.egg-info", "__pycache__", ".pytest_cache"))
    subprocess.run([sys.executable, "scripts/make_scenario.py"], cwd=work, check=True, capture_output=True)
    for sub in ("snapshots", "scenario/decisions", "eval/answer_key.yaml", "vendors/register.yaml"):
        a, b = ROOT / sub, work / sub
        files = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file()) if a.is_dir() else [None]
        for rel in files:
            pa, pb = (a / rel, b / rel) if rel else (a, b)
            assert pa.read_text() == pb.read_text(), pa
