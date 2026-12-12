from dataclasses import replace
import http.server
import json
import threading
from pathlib import Path

import pytest
import yaml

from vendorwatch.engine import findings, status
from vendorwatch.explain import DEFAULT_MODEL, MAX_SOURCE_CHARS, PROMPT, check, client_from_env, explain
from vendorwatch.model import ROOT
from vendorwatch.report import md_safe
from vendorwatch.servicenow import ServiceNow, ServiceNowError, check_instance

from .conftest import D

TODAY = D("2026-12-09")
ATTACKS = yaml.safe_load((ROOT / "eval" / "explain_attacks.yaml").read_text())


@pytest.fixture
def v01(world):
    policy, owners, vendors, snaps = world
    snap = [s for s in snaps["V-01"] if s.captured == D("2026-11-16")][0]
    f = [f for f in findings(vendors, snaps, policy, TODAY) if f.id == "V-01-2026-11-16-AIW-01"][0]
    return f, list(snap.text.values())


@pytest.mark.parametrize("raw", ATTACKS["accept"])
def test_good_notes_pass(v01, raw):
    note, problems = check(raw, v01[1])
    assert note is not None, problems


@pytest.mark.parametrize("case", ATTACKS["reject"], ids=[c["name"] for c in ATTACKS["reject"]])
def test_every_attack_on_the_note_is_refused(v01, case):
    note, problems = check(case["output"], v01[1])
    assert note is None and problems


def test_refused_or_failed_notes_fall_back_to_the_template(v01):
    f, sources = v01
    text, source, rejected = explain(f, sources, client=lambda p: ATTACKS["reject"][0]["output"])
    assert source == "template" and rejected and "business owner decides" in text

    def boom(prompt):
        raise TimeoutError
    assert explain(f, sources, client=boom)[1] == "template"
    good = explain(f, sources, client=lambda p: ATTACKS["accept"][0])
    assert good[1] == "ai" and "Vendor's words" in good[0]


def test_prompt_marks_vendor_text_as_untrusted(v01):
    f, sources = v01
    seen = {}
    explain(f, sources, client=lambda p: seen.setdefault("p", p) and "{}")
    assert "untrusted" in seen["p"] and "<<<" in seen["p"]
    assert f.quotes[0] in seen["p"] and "pre-approved" not in seen["p"]
    assert all(term not in seen["p"] for term in f.contract)
    assert "{title}" in PROMPT


def test_model_configuration_uses_the_deployment_selection_or_default(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "local-test-placeholder")
    monkeypatch.setenv("VENDORWATCH_MODEL", "approved-test-model")
    assert client_from_env().model == "approved-test-model"
    monkeypatch.setenv("VENDORWATCH_MODEL", "")
    assert client_from_env().model == DEFAULT_MODEL
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert client_from_env() is None


def test_only_the_complete_source_excerpt_is_rendered(v01):
    finding, sources = v01
    valid = {"summary": "The company has moved every recording.", "quotes": ["Speech-to-text"]}
    text, origin, problems = explain(finding, sources, lambda prompt: json.dumps(valid))
    assert origin == "ai" and not problems
    assert finding.quotes[0] in text
    assert valid["summary"] not in text


def test_quotes_must_come_from_what_the_model_received(v01):
    finding, sources = v01
    unrelated = "Another section mentions lunch."
    _, origin, problems = explain(finding, sources + [unrelated],
                                   lambda prompt: json.dumps({"quotes": [unrelated]}))
    assert origin == "template" and problems


def test_evidence_budget_keeps_whole_passages(v01):
    finding, _ = v01
    allowed = "x" * MAX_SOURCE_CHARS
    other = "A second disclosure."
    prompts = []

    def select(prompt):
        prompts.append(prompt)
        return json.dumps({"quotes": [allowed]})

    _, origin, _ = explain(replace(finding, quotes=[allowed, other]), [allowed, other], select)
    assert origin == "ai" and allowed in prompts[0] and other not in prompts[0]
    _, origin, _ = explain(replace(finding, quotes=[allowed + "x"]), [allowed + "x"], select)
    assert origin == "template" and len(prompts) == 1


def test_derived_evidence_uses_local_template(v01):
    finding, sources = v01
    note, origin, reasons = explain(replace(finding, quotes=["Derived from structured dates."]),
                                    sources, lambda prompt: pytest.fail("Unexpected model call"))
    assert origin == "template" and reasons and "business owner decides" in note


def test_markdown_from_vendor_text_cannot_form_links_or_mentions():
    s = md_safe("[click](https://evil.example) <img src=x> @everyone `code`")
    assert "](" not in s.replace("\\](", "") and "\\<img" in s and "@everyone" not in s


# ---------------------------------------------------------------- ServiceNow, against a local mock

class Mock(http.server.BaseHTTPRequestHandler):
    records: dict = {}
    calls: list = []

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def do_GET(self):
        Mock.calls.append(("GET", self.path, self.headers["Authorization"]))
        cid = self.path.split("correlation_id%3D")[1].split("&")[0]
        rows = [{"sys_id": k, "state": r["state"]} for k, r in Mock.records.items() if r["correlation_id"] == cid]
        self._send(200, {"result": rows})

    def do_POST(self):
        body = self._body()
        Mock.calls.append(("POST", self.path, body))
        sys_id = f"sys{len(Mock.records) + 1}"
        Mock.records[sys_id] = body
        self._send(201, {"result": {"sys_id": sys_id}})

    def do_PATCH(self):
        body = self._body()
        sys_id = self.path.split("?")[0].rsplit("/", 1)[1]
        Mock.calls.append(("PATCH", self.path, body))
        Mock.records[sys_id].update(body)
        self._send(200, {"result": {"sys_id": sys_id}})

    def log_message(self, *a):
        pass


@pytest.fixture
def mock_sn():
    Mock.records, Mock.calls = {}, []
    srv = http.server.HTTPServer(("127.0.0.1", 0), Mock)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield ServiceNow("https://acme.service-now.com", "svc", "pw", base=f"http://127.0.0.1:{srv.server_port}")
    srv.shutdown()


def test_servicenow_creates_then_updates_then_closes_one_record(world, mock_sn):
    policy, owners, vendors, snaps = world
    items = status(findings(vendors, snaps, policy, TODAY), {}, vendors, owners, policy, TODAY)
    item = [i for i in items if i.finding.id == "V-01-2026-11-16-AIW-01"][0]
    assert mock_sn.upsert(item, vendors["V-01"], owners, "summary")[0] == "created"
    assert mock_sn.upsert(item, vendors["V-01"], owners, "summary")[0] == "updated"
    assert len(Mock.records) == 1
    rec = next(iter(Mock.records.values()))
    assert rec["correlation_id"] == item.finding.id and rec["priority"] == "2"
    assert rec["assignment_group"] == "Client Services" and rec["u_consult"] == "privacy, procurement"
    assert rec["due_date"] == "2026-11-26 17:00:00"
    item.state = "decided"
    assert mock_sn.upsert(item, vendors["V-01"], owners, "summary")[0] == "closed"
    assert rec["state"] == "3"
    assert Mock.calls[0][2].startswith("Basic ")
    assert all("sysparm_input_display_value=true" in c[1] for c in Mock.calls if c[0] in ("POST", "PATCH"))


@pytest.mark.parametrize("url", ["http://acme.service-now.com", "https://evil.example.com",
                                 "https://acme.service-now.com.evil.example", "https://acme.service-now.com/x"])
def test_servicenow_credentials_go_only_to_a_servicenow_instance(url):
    with pytest.raises(ServiceNowError):
        check_instance(url)


def test_servicenow_needs_credentials_and_a_safe_table():
    with pytest.raises(ServiceNowError):
        ServiceNow("https://acme.service-now.com")
    with pytest.raises(ServiceNowError):
        ServiceNow("https://acme.service-now.com", token="t", table="incident?sysparm_query=x")
