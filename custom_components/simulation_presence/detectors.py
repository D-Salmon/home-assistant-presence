"""Independent night and away sensor lists. No arming or disarming."""
import asyncio
import logging
from time import monotonic

_LOG = logging.getLogger(__name__)
MODES = {"armed_night": "night", "armed_away": "away"}
TESTS = {"Test nuit": "night", "Test absence": "away"}
LIVE = "Actif · Somfy"
PARALLEL = "Somfy + locale"


def phone_targets(value):
    if isinstance(value, str):
        value = [value]
    return list(dict.fromkeys(item for item in (value or [])
                              if isinstance(item, str) and item.startswith("mobile_app_")))


class Detectors:
    def __init__(self, runtime, later, local=False):
        self.rt = runtime
        self.later = later
        self.local = local
        self.panel = runtime.alarm.local_panel if local else runtime.alarm.panel
        self.groups = {mode: set(runtime.entry.data.get("sensors_" + mode, []))
                       for mode in MODES.values()}
        self.watch = sorted({self.panel} | self.groups["night"] | self.groups["away"])
        self.pending = None
        self.generation = 0
        self.last = ""
        self.cooldown = 0

    def refresh(self):
        if entity := self.rt.entities.get("detectors"):
            entity.async_write_ha_state()

    def cancel(self):
        self.generation += 1
        if self.pending:
            self.pending()
            self.pending = None
            self.last = "Déclenchement annulé"
        self.refresh()

    def current(self):
        if self.rt.stopped:
            return None
        setting = self.rt.settings["detectors"]
        panel = self.rt.hass.states.get(self.panel)
        if self.local and setting != PARALLEL:
            return None
        if setting == PARALLEL and not getattr(self.rt.alarm, "local_panel", None):
            return None
        if not panel:
            return None
        if setting in TESTS and panel.state == "disarmed":
            return TESTS[setting], False
        if setting in (LIVE, PARALLEL) and panel.state in MODES:
            return MODES[panel.state], True
        return None

    @property
    def has_phone(self):
        return bool(phone_targets(self.rt.entry.data.get("phone")))

    async def notify_phone(self, text, *, channel, title="Détecteurs"):
        targets = phone_targets(self.rt.entry.data.get("phone"))
        if not targets:
            raise ValueError("Choisissez un téléphone dans Reconfigurer.")
        results = await asyncio.gather(*(
            self.rt.hass.services.async_call(
                "notify", target,
                {"title": title, "message": text, "data": {"channel": channel}},
                blocking=True)
            for target in targets
        ), return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException):
                raise result

    async def test_phone(self):
        await self.notify_phone("Test de notification · Simulation de présence. Aucune alarme déclenchée par ce test.",
                                channel="Alarme")

    async def report(self, text):
        self.last = text
        self.refresh()
        if self.has_phone:
            try:
                await self.notify_phone(text, channel="Alarme")
            except Exception:
                _LOG.exception("Échec de notification pour au moins un téléphone")

    async def event(self, event):
        old = event.data.get("old_state")
        new = event.data.get("new_state")
        entity = event.data["entity_id"]
        if self.rt.stopped:
            return
        if entity == self.panel:
            if not old or not new or old.state != new.state:
                self.cancel()
                self.cooldown = 0
            return
        mode = self.current()
        if (not mode or not old or not new or old.state != "off" or new.state != "on"
                or entity not in self.groups[mode[0]] or self.pending
                or monotonic() < self.cooldown):
            return
        label = "Nuit" if mode[0] == "night" else "Absence"
        source = f"{label} · {new.attributes.get('friendly_name') or entity}"
        delay = int(self.rt.settings["detector_delay"])
        if self.rt.settings["detectors"] == PARALLEL:
            source = ("Locale · " if self.local else "Somfy · ") + source
        token = self.generation

        async def fire(_now):
            if token != self.generation:
                return
            self.pending = None
            if self.current() != mode:
                return
            if not mode[1]:
                await self.report("Test sans sirène · " + source)
                return
            panel = self.rt.hass.states.get(self.panel)
            if not (int(panel.attributes.get("supported_features") or 0) & 8):
                await self.report("Commande indisponible · " + source)
                return
            self.cooldown = monotonic() + 30
            try:
                await self.rt.hass.services.async_call(
                    "alarm_control_panel", "alarm_trigger",
                    {"entity_id": self.panel}, blocking=True)
            except Exception:
                _LOG.exception("Échec du déclenchement de la centrale")
                await self.report("Échec de la commande · " + source)
                return
            await self.report("Déclenchement demandé · " + source)

        if delay:
            self.last = f"{source} · délai de {delay} s"
            self.pending = self.later(self.rt.hass, delay, fire)
            self.refresh()
        else:
            await fire(None)
