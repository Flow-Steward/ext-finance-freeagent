"""The bundle against the real host. Runs only where the Flow Steward source is at /app.

Core builds the envelope and reads the answer with its own code; only the subprocess and
FreeAgent's HTTP API are replaced. Private host imports are confined to tests; the runtime
uses only the public SDK.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from conftest import TOKEN, envelope, invoke, reply
from test_host_connection import COMPANY, HOST_OAUTH

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not Path("/app/core").is_dir(), reason="needs the host source")


@pytest.fixture
def host(monkeypatch):
    monkeypatch.syspath_prepend("/app")
    from core.infrastructure.extension_runtime.extension_runtime_compile import (
        compile_extension_bundle,
    )

    bundle = compile_extension_bundle(ROOT, logical_bundle_dir_name="flowsteward_freeagent")
    assert bundle["status"] == "valid", bundle
    return bundle


def _run_in_process(*responses: Any):
    """Stand in for the extension subprocess: run the real handler on what Core wrote."""
    sent: list[Any] = []

    def run(command, *, input_text: str = "", **_: Any):
        result, requests, _ = invoke(json.loads(input_text), *responses)
        sent.extend(requests)
        return (0 if result["ok"] else 2), json.dumps(result), "", False

    return run, sent


@pytest.mark.parametrize(
    ("connection_type", "subject"),
    [("freeagent_company", "production:acme"), ("freeagent_sandbox_company", "sandbox:acme")],
)
def test_the_host_post_connect_check_records_a_healthy_company(host, connection_type, subject):
    from core.application.extensions.oauth_connection_runtime_config import (
        runtime_connection_config,
    )
    from core.application.extensions.oauth_post_connect import (
        oauth_post_connect_result_from_invocation,
    )
    from core.infrastructure.extension_runtime import extension_runtime_invocation
    from core.infrastructure.runtime.extension_oauth_db_adapters import (
        _extension_post_connect_invoker,
    )

    # What the host stores right after authorization: no settings, only its own status.
    row = {"connection_config": {"oauth": dict(HOST_OAUTH)}}
    run, sent = _run_in_process(reply(COMPANY))
    # Target and context exactly as oauth_callback_post_connect_runtime builds them.
    with patch.object(extension_runtime_invocation, "_run_subprocess_capped", side_effect=run):
        invocation = _extension_post_connect_invoker(
            extension=host,
            action_id="verify_company",
            target={
                "connection_id": "company-1",
                "connection": {
                    "connection_id": "company-1",
                    "config": runtime_connection_config(row),
                    "secrets": {"access_token": TOKEN},
                },
            },
            context={
                "account_id": "a",
                "project_id": "p",
                "connection_id": "company-1",
                "connection_type": connection_type,
                "granted_scopes": [],
            },
        )
    result = oauth_post_connect_result_from_invocation(invocation)
    assert (result.health, result.error_code, result.subject) == ("ok", None, subject)
    assert len(sent) == 1 and sent[0].full_url.endswith("/v2/company")


def test_an_operation_on_a_connected_company_works(host):
    from core.application.extensions.oauth_connection_runtime_config import (
        runtime_connection_config,
    )

    row = {"connection_config": {"oauth": {**HOST_OAUTH, "subject": "production:acme"}}}
    payload = envelope("get_contact", id="7")
    payload["action"]["target"]["connection"]["config"] = runtime_connection_config(row)
    result, sent, _ = invoke(payload)
    assert result["ok"] is True, result
    assert sent[0].full_url == "https://api.freeagent.com/v2/contacts/7"
