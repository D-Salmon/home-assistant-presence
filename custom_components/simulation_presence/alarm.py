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
        self.stop_test = None

    @property
    def testing(self):
        return self.stop_test is not None

    def notify(self):
        if button := self.rt.entities.get("test"):
            button.async_write_ha_state()

    async def toggle_test(self):
        """Start or stop a local test, without calling any alarm service."""
        async with self.rt.lock:
            if self.rt.stopped or self.rt.hass.states.is_state(self.panel, "triggered"):
                raise ValueError("Test impossible pendant une alerte.")
            if self.testing:
                await self.finish()
            else:
                if self.snapshot is not None:
                    raise ValueError("Alerte en cours.")
                token = self.generation

                async def timeout(_now):
                    async with self.rt.lock:
                        if token != self.generation or not self.testing:
                            return
                        self.stop_test = lambda: None
                        await self.finish()
                    await self.rt.tick()

                self.stop_test = self.later(self.rt.hass, 6, timeout)
                self.notify()
                await self.reconcile()
                if not self.snapshot:
                    await self.finish()
                    raise ValueError("Aucun éclairage disponible pour le test.")
                return
        await self.rt.tick()

    def requested(self):
        return not self.rt.stopped and (self.testing or (
            self.rt.settings["alerte"] and self.rt.hass.states.is_state(self.panel, "triggered")))

    async def reconcile(self):
        """Called only while holding the runtime lock."""
        if self.testing and self.rt.hass.states.is_state(self.panel, "triggered"):
            await self.finish()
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

        delay = 1 if self.testing else int(self.rt.settings["duree_on" if on else "duree_off"])
        self.cancel = self.later(self.rt.hass, delay, next_pulse)

    async def finish(self):
        was_test = self.testing
        if was_test:
            self.stop_test()
            self.stop_test = None
            self.notify()
        self.generation += 1
        if self.cancel:
            self.cancel()
            self.cancel = None
        previous, self.snapshot = self.snapshot, None
        if previous and (was_test or self.rt.settings["restaurer"]):
            try:
                await self.reproduce(self.rt.hass, previous)
            except Exception:
                _LOG.exception("Restauration des lumières impossible")
