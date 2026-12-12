# Connecting ServiceNow

Vendor risk work in banks and insurers usually lives in ServiceNow. The watch can put each change in the
owning team's ServiceNow queue as well as in a GitHub issue: one record per change, found again by
`correlation_id` on every weekly run, so it is updated rather than duplicated, and closed when a valid
decision is recorded.

**Status:** the connector is tested against a local mock of the ServiceNow Table API
(`tests/test_explain_and_tools.py`). It has not yet been run against a live instance.

## Ten minutes with a free developer instance

1. Request a free Personal Developer Instance at developer.servicenow.com.
2. Create a table: System Definition › Tables › New. Label *AI vendor re-review*, extends **Task**.
   ServiceNow names it `u_ai_vendor_rereview`. Add string columns: `u_vendor`, `u_rule`, `u_severity`,
   `u_decides`, `u_consult`, `u_objection_deadline`.
3. Create one assignment group per business owner, named as `servicenow_group` in `owners.yaml`
   (for example *Client Services*), or edit those names to match groups you already have.
4. Create an integration user that may create and update records in that table, and nothing else.
5. In GitHub, add repository secrets (Settings › Secrets and variables › Actions). Type them there,
   never into a chat, an issue or a file:
   - `SERVICENOW_INSTANCE`: `https://<your-instance>.service-now.com`
   - `SERVICENOW_USER` and `SERVICENOW_PASSWORD`, or `SERVICENOW_TOKEN` for OAuth
   - optional variable `SERVICENOW_TABLE` if you used another table name
6. Run the Weekly vendor AI watch workflow. The ServiceNow step runs only when the secrets exist.

## What it sends

| Field | Value |
|---|---|
| `short_description` | `[HIGH] Lumen Notes: the vendor disclosed a new AI processing role (Tessellate AI)` |
| `correlation_id` | the change ID, for example `V-01-2026-11-16-AIW-01` |
| `priority` | 2 high, 3 medium, 4 low |
| `due_date` | the rule-set due date |
| `assignment_group` | the business owner's group |
| `u_consult` | who must co-sign a high-severity decision |
| `state` | 1 (Open), then 3 (Closed Complete) when a valid decision is merged |

## Safety

Credentials come only from the environment and are sent only to an `https://*.service-now.com` host:
anything else is refused before a request is made. The table name is checked so it cannot carry a query.
ServiceNow is a second queue, not the record of the decision: the decision and its chain stay in Git,
where the decision check and the code-owner approval apply.
