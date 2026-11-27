import json
from pathlib import Path

import pytest

import idruide_modules as m

BASE = "https://sa.example.test"
CONFIG = {"base_url": BASE + "/", "api_key": "tok-soar", "tags_api_key": "tok-tags"}
SENT = {
    "action": "lock",
    "status": "sent",
    "sent": [{"profileId": "P1", "os": "IOS", "command": "Lock"}],
    "unsupported": [],
}


def make(cls, config=CONFIG):
    action = cls()
    action.module.configuration = config
    return action


def test_device_action_posts_the_action_its_parameters_and_the_audit_fields(requests_mock):
    mock = requests_mock.post(f"{BASE}/v1/actions/email/ann%40acme.fr", json=SENT)
    res = make(m.LockDevice).run(
        {"subject_type": "email", "subject": "ann@acme.fr", "message": "Call the SOC", "pin": "", "reference": "ALx1"}
    )
    assert res == SENT
    assert mock.last_request.headers["Authorization"] == "Bearer tok-soar"
    assert mock.last_request.json() == {
        "action": "lock",
        "parameters": {"message": "Call the SOC"},
        "reference": "ALx1",
    }


def test_remove_app_sends_the_app(requests_mock):
    mock = requests_mock.post(f"{BASE}/v1/actions/serialNumber/SN%2F1", json={**SENT, "action": "remove_app"})
    make(m.RemoveApp).run({"subject_type": "serialNumber", "subject": "SN/1", "app": "com.evil.app"})
    assert mock.last_request.json() == {"action": "remove_app", "parameters": {"app": "com.evil.app"}}


def test_a_refusal_fails_the_node(requests_mock):
    requests_mock.post(f"{BASE}/v1/actions/email/x%40acme.fr", status_code=403, text="action wipe is not allowed")
    with pytest.raises(RuntimeError, match="403"):
        make(m.WipeDevice).run({"subject_type": "email", "subject": "x@acme.fr"})


def test_tags_use_the_tag_api_token(requests_mock):
    put = requests_mock.put(
        f"{BASE}/v1/tags/username/ann", json={"status": "recorded", "values": {"risk": "critical"}}
    )
    delete = requests_mock.delete(f"{BASE}/v1/tags/username/ann", status_code=204)
    args = {"subject_type": "username", "subject": "ann"}
    assert make(m.SetTag).run({**args, "values": {"risk": "critical"}, "ttl_seconds": 3600})["status"] == "recorded"
    assert put.last_request.headers["Authorization"] == "Bearer tok-tags"
    assert put.last_request.json() == {"values": {"risk": "critical"}, "ttlSeconds": 3600}
    assert make(m.ClearTag).run(args) == {}
    assert delete.called
    with pytest.raises(ValueError, match="tags_api_key"):
        make(m.SetTag, {"base_url": BASE, "api_key": "tok-soar"}).run({**args, "values": {"risk": "low"}})


def test_account_validation(requests_mock):
    validator = m.IdruideAccountValidator()
    validator.module.configuration = CONFIG
    requests_mock.get(f"{BASE}/v1/actions", json=[{"action": "lock"}])
    assert validator.validate() is True
    requests_mock.get(f"{BASE}/v1/actions", status_code=401)
    assert validator.validate() is False


def test_every_action_json_is_registered_and_names_its_parameters():
    root = Path(__file__).parent.parent
    main = (root / "main.py").read_text()
    classes = {c.action: c for c in m.DeviceAction.__subclasses__()}
    for path in root.glob("action_*.json"):
        spec = json.loads(path.read_text())
        assert f'"{spec["docker_parameters"]}"' in main, path.name
        if spec["docker_parameters"].startswith("device_"):
            cls = classes[spec["slug"]]
            extra = set(spec["arguments"]["properties"]) - {"subject_type", "subject", "reason", "reference"}
            assert extra == set(cls.parameters), path.name
