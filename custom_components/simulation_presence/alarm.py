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
        self.local_panel = next(iter(runtime.entry.data.get("local_panel") or []), None)
        self.panels = list(dict.fromkeys(filter(None, (self.panel, self.local_panel))))
        self.snapshot = None
        self.cancel = None
        self.cover_cycle = False
        self.generation = 0
        self.stop_test = None
        self.sirens_started = set()
        self.siren_timer = None
        self.siren_cycle = False

    def triggered(self):
        return any(self.rt.hass.states.is_state(panel, "triggered") for panel in self.panels)

    async def command_siren(self, entity, start):
        payload = {"entity_id": entity}
        state = self.rt.hass.states.get(entity)
        if start and state and state.attributes.get("supported_features", 0) & 16:
            payload["duration"] = 60
        try:
            await asyncio.wait_for(self.rt.hass.services.async_call(
                "siren", "turn_on" if start else "turn_off", payload, blocking=True), 5)
        except Exception:
            _LOG.exception("Échec de commande de la sirène %s", entity)

    async def stop_sirens(self):
        if self.siren_timer:
            self.siren_timer()
            self.siren_timer = None
        targets, self.sirens_started = self.sirens_started, set()
        await asyncio.gather(*(self.command_siren(e, False) for e in targets))

    async def sync_sirens(self):
        if self.rt.stopped or not self.triggered():
            self.siren_cycle = False
            if self.sirens_started:
                await self.stop_sirens()
            return
        if self.siren_cycle:
            return
        self.siren_cycle = True
        for entity in self.rt.entry.data.get("sirens", []):
            state = self.rt.hass.states.get(entity)
            if (entity.startswith("siren.") and state and state.state == "off"
                    and (state.attributes.get("supported_features", 0) & 3) == 3):
                self.sirens_started.add(entity)
        if not self.sirens_started:
            return
        targets = self.sirens_started

        async def timeout(_now):
            async with self.rt.lock:
                if self.sirens_started is targets:
                    self.siren_timer = None
                    await self.stop_sirens()

        self.siren_timer = self.later(self.rt.hass, 60, timeout)
        await asyncio.gather(*(self.command_siren(e, True) for e in targets))

    @property
    def testing(self):
        return self.stop_test is not None

    def notify(self):
        if button := self.rt.entities.get("test"):
            button.async_write_ha_state()

    async def toggle_test(self):
        """Start or stop a local test, without calling any alarm service."""
        async with self.rt.lock:
            if self.rt.stopped or self.triggered():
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

    async def sync_covers(self):
        if not self.triggered():
            if self.local_panel or not any(self.rt.hass.states.is_state(self.panel, value)
                                           for value in ("unknown", "unavailable")):
                self.cover_cycle = False
            return False
        enabled = self.rt.settings.get("fermer_alarme")
        if self.rt.stopped or not enabled:
            return False
        if not self.cover_cycle:
            self.cover_cycle = True
            await self.close_shutters()
        return True

    async def close_shutters(self):
        states = self.rt.hass.states
        for entity in dict.fromkeys(self.rt.entry.data["volets"]):
            if self.rt.stopped or not self.triggered():
                break
            state = states.get(entity)
            if (not entity.startswith("cover.") or not state
                    or state.state not in ("open", "opening", "unknown")
                    or state.attributes.get("device_class") not in (None, "shutter", "blind")):
                continue
            try:
                await self.rt.hass.services.async_call(
                    "cover", "close_cover", {"entity_id": entity}, blocking=False)
            except Exception:
                _LOG.exception("Fermeture impossible pour %s", entity)

    def requested(self):
        return not self.rt.stopped and (self.testing or (
            self.rt.settings["alerte"] and self.triggered()))

    async def reconcile(self):
        """Called only while holding the runtime lock."""
        inhibit_schedule = await self.sync_covers()
        await self.sync_sirens()
        if self.testing and self.triggered():
            await self.finish()
        if not self.requested():
            await self.finish()
            return inhibit_schedule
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

        delay = float(self.rt.settings["duree_on" if on else "duree_off"])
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
