"""Every OAuth connection type can be connected from the extension's own pages.

Flow Steward shows the Connect form only on a project-scoped page whose connection_form
names the connection type, its OAuth provider and one of the provider's authorization
intents. FreeAgent 0.1.2 had none: the OAuth configurations could be saved, but no
connection could be created.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "extension.yaml").read_text())
CONNECTION_TYPES = json.loads((ROOT / "contracts/connection_types.yaml").read_text())[
    "connection_types"
]
PROVIDERS = {
    p["provider_id"]: p for p in MANIFEST["runtime"]["extension_contract_v2"]["oauth_providers"]
}


def pages() -> list[dict]:
    refs = json.loads((ROOT / "ui/ui_manifest.yaml").read_text())["pages"]
    return [json.loads((ROOT / "ui" / ref["ref"]).read_text()) for ref in refs]


def connect_forms() -> dict[str, tuple[dict, dict]]:
    found = {}
    for page in pages():
        for component in page["components"]:
            if component["type"] == "connection_form":
                found[component["data"]["connection_type"]] = (page, component["data"])
    return found


@pytest.mark.parametrize("connection_type", [t["connection_type_id"] for t in CONNECTION_TYPES])
def test_every_oauth_connection_type_has_a_connect_form(connection_type):
    forms = connect_forms()
    assert connection_type in forms, f"no page connects {connection_type}"
    page, data = forms[connection_type]
    declared = next(t for t in CONNECTION_TYPES if t["connection_type_id"] == connection_type)
    provider = PROVIDERS[data["oauth_provider_id"]]
    assert page["project_scoped"] is True
    assert data["oauth_provider_id"] == declared["auth"]["provider_id"]
    assert data["oauth_intent"] in {i["intent_id"] for i in provider["authorization_intents"]}
    actions = json.loads((ROOT / "ui/actions/actions.yaml").read_text())["actions"]
    assert data["test_action"] in {a["action_id"] for a in actions}
