from typing import Any
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from sekoia_automation.account_validator import AccountValidator
from sekoia_automation.action import Action
from urllib3.util.retry import Retry

TIMEOUT = 30


def session() -> requests.Session:
    """Retries connection errors and 429/5xx, POST included: sending lock or wipe twice does no harm."""
    s = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 502, 503, 504], allowed_methods=None)
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    return s


def call(configuration: dict, key: str, method: str, path: str, body: dict | None = None) -> dict:
    token = configuration.get(key)
    if not token:
        raise ValueError(f"{key} is not configured")
    response = session().request(
        method,
        f"{configuration['base_url'].rstrip('/')}{path}",
        json=body,
        headers={"Authorization": f"Bearer {token}"},
        timeout=TIMEOUT,
    )
    if not response.ok:
        raise RuntimeError(f"Secure Access answered {response.status_code}: {response.text[:500]}")
    return response.json() if response.content else {}


def subject_path(arguments: dict) -> str:
    return f"{quote(arguments['subject_type'], safe='')}/{quote(arguments['subject'], safe='')}"


class DeviceAction(Action):
    """One action of the Action API, sent to every enrolled device of the subject with its OS's command."""

    action: str
    parameters: tuple[str, ...] = ()

    def run(self, arguments: dict[str, Any]) -> dict:
        body: dict[str, Any] = {"action": self.action}
        params = {k: str(arguments[k]) for k in self.parameters if arguments.get(k) not in (None, "")}
        if params:
            body["parameters"] = params
        for k in ("reason", "reference"):
            if arguments.get(k):
                body[k] = arguments[k]
        return call(self.module.configuration, "api_key", "POST", f"/v1/actions/{subject_path(arguments)}", body)


class LockDevice(DeviceAction):
    action = "lock"
    parameters = ("message", "phone_number", "pin")


class RebootDevice(DeviceAction):
    action = "reboot"


class SyncPolicy(DeviceAction):
    action = "sync_policy"


class LocateDevice(DeviceAction):
    action = "locate"


class RingDevice(DeviceAction):
    action = "ring"


class EnableLostMode(DeviceAction):
    action = "lost_mode_on"
    parameters = ("message", "phone_number", "footnote")


class DisableLostMode(DeviceAction):
    action = "lost_mode_off"


class RemoveApp(DeviceAction):
    action = "remove_app"
    parameters = ("app",)


class ResetPasscode(DeviceAction):
    action = "reset_passcode"


class ShutdownDevice(DeviceAction):
    action = "shutdown"


class RemoveUser(DeviceAction):
    action = "remove_user"


class WipeDevice(DeviceAction):
    action = "wipe"
    parameters = ("pin",)


class SetTag(Action):
    def run(self, arguments: dict[str, Any]) -> dict:
        body: dict[str, Any] = {"values": arguments["values"]}
        if arguments.get("ttl_seconds"):
            body["ttlSeconds"] = int(arguments["ttl_seconds"])
        for k in ("evidence", "reference"):
            if arguments.get(k):
                body[k] = arguments[k]
        return call(self.module.configuration, "tags_api_key", "PUT", f"/v1/tags/{subject_path(arguments)}", body)


class ClearTag(Action):
    def run(self, arguments: dict[str, Any]) -> dict:
        return call(self.module.configuration, "tags_api_key", "DELETE", f"/v1/tags/{subject_path(arguments)}")


class IdruideAccountValidator(AccountValidator):
    """The Action API token works and the account holds the Secure Access licence."""

    def validate(self) -> bool:
        try:
            call(self.module.configuration, "api_key", "GET", "/v1/actions")
        except Exception:
            return False
        return True
