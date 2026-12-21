"""What Flow Steward really sends for a connected company.

0.1.3 refused both calls below on every real connection:

- An operation: the host adds the connection's OAuth status to its settings under
  ``config.oauth``, and the extension rejected that key as unknown settings.
- The check right after a company is authorized (``verify_company``): the host names the
  connection type in the action context and the account and project in its host scope,
  not in the target and the runtime context where an operation has them.
"""

from __future__ import annotations

from typing import Any

import pytest
from conftest import TOKEN, envelope, invoke, reply

PROD = "https://api.freeagent.com/v2"
SANDBOX = "https://api.sandbox.freeagent.com/v2"
HOST_OAUTH = {"lifecycle_status": "connected", "token_type": "Bearer"}
COMPANY = {
    "company": {
        "name": "Acme Ltd",
        "subdomain": "acme",
        "type": "UkLimitedCompany",
        "currency": "GBP",
    }
}


def post_connect(connection_type: str = "freeagent_sandbox_company") -> dict[str, Any]:
    """The post-connect envelope as Flow Steward 0.9.40 builds it, byte for byte in shape."""
    scope = {"account_id": "a", "project_id": "p"}
    return {
        "contract_version": "extension_host_v2",
        "mode": "action",
        "host": {
            "contract_version": "extension_host_v2",
            "operation": "command",
            "scope": {
                **scope,
                "workflow_id": None,
                "job_id": None,
                "group_id": None,
                "for_each_id": None,
                "step_id": None,
                "step_execution_id": None,
            },
            "principal": {},
        },
        "action": {
            "action_id": "verify_company",
            "page_id": None,
            "component_id": None,
            "context": {
                **scope,
                "connection_id": "company-1",
                "connection_type": connection_type,
                "granted_scopes": [],
            },
            "target": {
                "connection_id": "company-1",
                "connection": {
                    "connection_id": "company-1",
                    "config": {"oauth": dict(HOST_OAUTH)},
                    "secrets": {"access_token": TOKEN},
                },
            },
            "input": {},
        },
        "runtime_context": {
            "source": "extension_oauth_post_connect",
            "group_id": None,
            "for_each_id": None,
            "step_id": None,
            "step_execution_id": None,
        },
    }


def test_an_operation_accepts_the_oauth_status_the_host_adds():
    payload = envelope("get_contact", id="7")
    payload["action"]["target"]["connection"]["config"] = {
        "oauth": dict(HOST_OAUTH),
        "allow_create": False,
    }
    result, sent, _ = invoke(payload)
    assert result["ok"] is True, result
    assert sent[0].full_url == PROD + "/contacts/7"


def test_the_host_oauth_status_does_not_lift_a_write_switch():
    payload = envelope("create_contact", data={"organisation_name": "Acme"})
    payload["action"]["target"]["connection"]["config"] = {
        "oauth": dict(HOST_OAUTH),
        "allow_create": False,
    }
    result, sent, _ = invoke(payload)
    assert result["error_code"] == "write_disabled"
    assert sent == []


@pytest.mark.parametrize(
    ("connection_type", "base", "subject"),
    [
        ("freeagent_company", PROD, "production:acme"),
        ("freeagent_sandbox_company", SANDBOX, "sandbox:acme"),
    ],
)
def test_the_post_connect_check_verifies_the_company_it_was_sent(connection_type, base, subject):
    result, sent, _ = invoke(post_connect(connection_type), reply(COMPANY))
    assert result["ok"] is True, result
    assert result["result"]["subject"] == subject
    assert result["result"]["health"] == "ok"
    assert [request.full_url for request in sent] == [base + "/company"]
    assert sent[0].headers["Authorization"] == "Bearer " + TOKEN


@pytest.mark.parametrize(
    "mutate",
    [
        # The target and the context name different connection types or connections.
        lambda p: p["action"]["target"]["connection"].update(connection_type="freeagent_company"),
        lambda p: p["action"]["context"].update(connection_id="company-2"),
        # Neither names a FreeAgent connection type.
        lambda p: p["action"]["context"].pop("connection_type"),
        lambda p: p["action"]["context"].update(connection_type="quickbooks_company"),
        # Neither the runtime context nor the host scope names the account and project.
        lambda p: p.pop("host"),
        lambda p: p["host"]["scope"].update(project_id=""),
        # Unknown settings are still refused.
        lambda p: p["action"]["target"]["connection"]["config"].update(base_url="https://x.test"),
    ],
)
def test_the_post_connect_check_refuses_an_unclear_connection(mutate):
    payload = post_connect()
    mutate(payload)
    result, sent, _ = invoke(payload, reply(COMPANY))
    assert result["ok"] is False
    assert result["error_code"] == "invalid_connection"
    assert sent == []


@pytest.mark.parametrize(
    "mutate",
    [
        # The type only in the action context.
        lambda p: (
            p["action"]["target"]["connection"].pop("connection_type"),
            p["action"].update(context={"connection_type": "freeagent_company"}),
        ),
        # The account and project only in the host scope.
        lambda p: (
            p["runtime_context"].update(account_id="", project_id=""),
            p.update(host={"scope": {"account_id": "a", "project_id": "p"}}),
        ),
    ],
)
def test_operations_keep_needing_the_type_and_scope_where_the_host_puts_them(mutate):
    payload = envelope("get_contact", id="7")
    mutate(payload)
    result, sent, _ = invoke(payload)
    assert result["ok"] is False
    assert result["error_code"] == "invalid_connection"
    assert sent == []
