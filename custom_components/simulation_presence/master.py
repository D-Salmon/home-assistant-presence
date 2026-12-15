"""One-way, event-only mirroring. Never reconcile at startup or on a timer."""
import asyncio
import logging

_LOG = logging.getLogger(__name__)
SERVICES = {
    "armed_night": ("alarm_arm_night", 4),
    "armed_away": ("alarm_arm_away", 2),
    "disarmed": ("alarm_disarm", 0),
}
KNOWN = set(SERVICES) | {"armed_home", "armed_vacation", "armed_custom_bypass",
                         "arming", "disarming", "pending", "triggered"}


def follow_update(data, previous):
    """Consume form-only fields. Keep an existing secret only for the same pair."""
    pin = data.pop("alarmo_pin", "") or ""
    clear = data.pop("clear_pin", False)
    local = data.get("local_panel") or []
    if clear and pin:
        return "pin_conflict"
    if pin:
        if len(local) != 1 or local[0] == data["alarme"] or not pin.isascii() or not pin.isdigit():
            return "invalid_pin"
        data["_follow"] = dict(master_panel=data["alarme"], local_panel=local[0], local_code=pin)
    elif clear or (previous and (previous["master_panel"] != data["alarme"]
                                or local != [previous["local_panel"]])):
        # An explicit empty override also prevents falling back to an old YAML secret.
        data["_follow"] = {}
    return None


class Master:
    def __init__(self, runtime, config):
        self.rt = runtime
        self.lock = asyncio.Lock()
        self.source = runtime.alarm.panel
        self.target = runtime.alarm.local_panel
        self.configured = bool(config)
        self.enabled = bool(config and self.target and self.target != self.source
                            and self.source == config["master_panel"]
                            and self.target == config["local_panel"])
        self._code = config["local_code"] if self.enabled else None
        self.issue = ""

    def warn(self, message):
        self.issue = message
        self.rt.detectors.refresh()

    async def event(self, event):
        if (not self.enabled or self.rt.stopped or not self.rt.hass.is_running
                or event.data["entity_id"] != self.source
                or self.rt.settings["detectors"] != "Somfy + locale"):
            return
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if (not old or not new or old.state not in KNOWN or old.state == new.state
                or new.state not in SERVICES or old.attributes.get("restored")
                or new.attributes.get("restored")):
            return
        async with self.lock:
            current = self.rt.hass.states.get(self.source)
            if (self.rt.stopped or not self.rt.hass.is_running
                    or self.rt.settings["detectors"] != "Somfy + locale"
                    or not current or current.state != new.state
                    or current.last_changed != new.last_changed):
                return
            panel = self.rt.hass.states.get(self.target)
            if not panel or panel.state not in KNOWN:
                self.warn("Centrale locale indisponible. Vérifiez son état.")
                return
            if panel.state == new.state:
                self.warn("")
                return
            action, flag = SERVICES[new.state]
            if flag and (panel.state in ("pending","triggered","disarming")
                         or not (panel.attributes.get("supported_features", 0) & flag)):
                self.warn("Armement local impossible. Vérifiez la centrale locale.")
                return
            data = {"entity_id": self.target}
            if not flag or panel.attributes.get("code_arm_required") is not False:
                data["code"] = self._code
            self.warn("")
            try:
                await asyncio.wait_for(self.rt.hass.services.async_call(
                    "alarm_control_panel", action, data, blocking=True), timeout=12)
            except Exception:
                _LOG.warning("Commande locale non confirmée pour %s", self.target)
                self.warn("Commande locale non confirmée. Vérifiez les deux états.")
