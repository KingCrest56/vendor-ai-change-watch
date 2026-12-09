"""Send each change to a ServiceNow queue, so it lands where vendor risk work already happens.

Uses the standard Table API. One record per change, found again by correlation_id, so a weekly
run updates instead of duplicating. Credentials come from the environment (GitHub secrets),
never from a file, and are only ever sent to an https://*.service-now.com instance.

Default table: u_ai_vendor_rereview, a custom table extending Task (see docs/servicenow.md).
"""
from __future__ import annotations

import base64
import json
import os
import urllib.parse
import urllib.request
from urllib.parse import urlparse

from .engine import Item

PRIORITY = {"high": "2", "medium": "3", "low": "4"}
OPEN, CLOSED = "1", "3"  # Task states: 1 Open, 3 Closed Complete
DISPLAY = "sysparm_input_display_value=true"  # so the assignment group can be given by name


class ServiceNowError(RuntimeError):
    pass


def check_instance(url: str) -> str:
    u = urlparse(url)
    if u.scheme != "https" or not u.hostname or not u.hostname.endswith(".service-now.com") or u.path not in ("", "/"):
        raise ServiceNowError("instance must look like https://<name>.service-now.com; credentials are sent nowhere else")
    return f"https://{u.hostname}"


class ServiceNow:
    def __init__(self, instance: str, user: str | None = None, password: str | None = None,
                 token: str | None = None, table: str = "u_ai_vendor_rereview", opener=None, base: str | None = None):
        self.base = base or check_instance(instance)  # 'base' is only for tests against a local mock
        if token:
            self.auth = f"Bearer {token}"
        elif user and password:
            self.auth = "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()
        else:
            raise ServiceNowError("set SERVICENOW_TOKEN, or SERVICENOW_USER and SERVICENOW_PASSWORD")
        if not table.replace("_", "").isalnum():
            raise ServiceNowError("table name may hold only letters, digits and underscores")
        self.table = table
        self.open = opener or urllib.request.urlopen

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": self.auth, "Accept": "application/json",
                                              "Content-Type": "application/json"})
        with self.open(req, timeout=30) as resp:
            if resp.status not in (200, 201):
                raise ServiceNowError(f"{method} {path}: HTTP {resp.status}")
            return json.loads(resp.read() or b"{}")

    def find(self, correlation_id: str) -> dict | None:
        q = urllib.parse.urlencode({"sysparm_query": f"correlation_id={correlation_id}",
                                    "sysparm_fields": "sys_id,state", "sysparm_limit": "1"})
        rows = self._call("GET", f"/api/now/table/{self.table}?{q}").get("result", [])
        return rows[0] if rows else None

    def upsert(self, item: Item, vendor, owners, summary: str) -> tuple[str, str]:
        f = item.finding
        record = {
            "short_description": f"[{f.severity.upper()}] {vendor.name}: {f.title[:1].lower() + f.title[1:]} ({f.subject})"[:160],
            "description": summary,
            "correlation_id": f.id,
            "correlation_display": "vendorwatch",
            "priority": PRIORITY[f.severity],
            "due_date": f"{f.due} 17:00:00",
            "assignment_group": owners.roles[f.decide]["servicenow_group"],
            "u_vendor": vendor.name,
            "u_rule": f.rule,
            "u_severity": f.severity,
            "u_decides": f.decide,
            "u_consult": ", ".join(f.consult),
            "u_objection_deadline": str(f.objection_deadline or ""),
            "state": CLOSED if not item.open else OPEN,
        }
        existing = self.find(f.id)
        if existing:
            if existing.get("state") == record["state"] == CLOSED:
                return "unchanged", existing["sys_id"]
            res = self._call("PATCH", f"/api/now/table/{self.table}/{existing['sys_id']}?{DISPLAY}", record)
            return ("closed" if not item.open else "updated"), res.get("result", {}).get("sys_id", existing["sys_id"])
        if not item.open:
            return "skipped", ""
        res = self._call("POST", f"/api/now/table/{self.table}?{DISPLAY}", record)
        return "created", res.get("result", {}).get("sys_id", "")


def from_env(**kw) -> ServiceNow | None:
    instance = os.environ.get("SERVICENOW_INSTANCE")
    if not instance:
        return None
    return ServiceNow(instance, os.environ.get("SERVICENOW_USER"), os.environ.get("SERVICENOW_PASSWORD"),
                      os.environ.get("SERVICENOW_TOKEN"), os.environ.get("SERVICENOW_TABLE", "u_ai_vendor_rereview"), **kw)
