"""One cancellable timer, serialized with the presence scheduler."""
import asyncio
import logging

DEFAULT_PANEL = "alarm_control_panel.somfy_home_alarm_maison"
_LOG = logging.getLogger(__name__)


class Alarm:
    def __init__(self, runtime, later, reproduce):
        self.rt = runtime
        self.later = later
        self.reproduce = reproduce
        self.panel = runtime.entry.data.get("alarme", DEFAULT_PANEL)
        self.snapshot = None
        self.cancel = None
        self.generation = 0

    def requested(self):
        return (not self.rt.stopped and self.rt.settings["alerte"]
                and self.rt.hass.states.is_state(self.panel, "triggered"))

    async def reconcile(self):
        """Called only while holding the runtime lock."""
        if not self.requested():
            await self.finish()
            return False
        if self.snapshot is None:
            data = self.rt.entry.data
            targets = data.get("flash_lights") or [
                data[k] for k in ("cuisine","bureau","couloir","chambre_1","chambre_2","chambre_3")
            ]
            self.snapshot = [state for entity in dict.fromkeys(targets)
                             if (state := self.rt.hass.states.get(entity)) is not None
                             and state.state in ("on", "off")]
            if not self.snapshot:
                self.snapshot = None
                return True
            await self.pulse(True)
        return True

    async def pulse(self, on):
        try:
            groups = {}
            for state in self.snapshot:
                domain = state.entity_id.split(".", 1)[0]
                groups.setdefault(domain, []).append(state.entity_id)
            await asyncio.gather(*(
                self.rt.hass.services.async_call(
                    domain, "turn_on" if on else "turn_off",
                    {"entity_id": targets}, blocking=True)
                for domain, targets in groups.items()
            ))
        except Exception:
            _LOG.exception("Commande de clignotement impossible")
            await self.finish()
            return
        token = self.generation

        async def next_pulse(_now):
            async with self.rt.lock:
                if token != self.generation:
                    return
                self.cancel = None
                if self.requested():
                    await self.pulse(not on)
                else:
                    await self.finish()

        delay = int(self.rt.settings["duree_on" if on else "duree_off"])
        self.cancel = self.later(self.rt.hass, delay, next_pulse)

    async def finish(self):
        self.generation += 1
        if self.cancel:
            self.cancel()
            self.cancel = None
        previous, self.snapshot = self.snapshot, None
        if previous and self.rt.settings["restaurer"]:
            try:
                await self.reproduce(self.rt.hass, previous)
            except Exception:
                _LOG.exception("Restauration des lumières impossible")
