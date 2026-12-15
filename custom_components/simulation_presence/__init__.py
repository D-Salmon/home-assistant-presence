"""Simulation de présence."""
import asyncio
import logging
from pathlib import Path
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from .base import VERSION
from homeassistant.const import Platform
from homeassistant.helpers.event import async_track_time_change, async_track_state_change_event, async_call_later
from homeassistant.helpers.state import async_reproduce_state
import voluptuous as vol
from homeassistant.helpers import config_validation as cv
from .entities import DOMAIN
from .master import Master
from .alarm import Alarm
from .away import update
from .detectors import Detectors
from homeassistant.util import dt
from .planner import DEFAULTS, schedule, valid

CONFIG_SCHEMA = vol.Schema({
    DOMAIN: vol.Schema({
        vol.Required("master_panel"): cv.entity_id,
        vol.Required("local_panel"): cv.entity_id,
        vol.Required("local_code"): vol.All(str, vol.Length(min=1)),
    })
}, extra=vol.ALLOW_EXTRA)

PLATFORMS = [Platform.BUTTON, Platform.SWITCH, Platform.SELECT, Platform.TIME, Platform.BINARY_SENSOR]
MAIN = ("couloir", "cuisine", "bureau")
ROOMS = ("chambre_1", "chambre_2", "chambre_3")
_LOG = logging.getLogger(__name__)

async def async_setup(hass, config):
    """Serve the bundled Lovelace card once, including after entry reloads."""
    hass.data[DOMAIN] = config.get(DOMAIN, {})
    path = Path(__file__).parent / "presence-card.js"
    url = "/simulation_presence/presence-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(path), False)])
    add_extra_js_url(hass, f"{url}?v={VERSION}")
    return True


async def async_setup_entry(hass, entry):
    runtime = entry.runtime_data = Runtime(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    runtime.cancel = async_track_time_change(hass, runtime.tick, second=0)
    runtime.unsub = async_track_state_change_event(hass, runtime.alarm.panels, runtime.tick)
    runtime.unsub_detectors = async_track_state_change_event(
        hass, runtime.detectors.watch, runtime.detectors.event)
    if runtime.local:
        entry.async_on_unload(async_track_state_change_event(
            hass, runtime.local.watch, runtime.local.event))
    if runtime.master.enabled:
        entry.async_on_unload(async_track_state_change_event(
            hass, [runtime.alarm.panel], runtime.master.event))
    await runtime.tick()
    return True

async def async_unload_entry(hass, entry):
    rt = entry.runtime_data
    rt.stopped = True
    rt.detectors.cancel()
    if rt.local:
        rt.local.cancel()
    async with rt.lock:
        await rt.alarm.stop_sirens()
        await rt.alarm.finish()
        if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
            rt.cancel()
            rt.unsub()
            rt.unsub_detectors()
            return True
        rt.stopped = False
        return False

class Runtime:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.settings = DEFAULTS | dict(entry.options)
        if "fin_weekend" not in entry.options:
            self.settings["fin_weekend"] = self.settings["fin"]
        self.lock = asyncio.Lock()
        self.stopped = False
        self.entities = {}
        self.alarm = Alarm(self, async_call_later, async_reproduce_state)
        self.master = Master(self, entry.data.get("_follow", hass.data.get(DOMAIN)))
        self.detectors = Detectors(self, async_call_later)
        self.local = Detectors(self, async_call_later, local=True) if self.alarm.local_panel else None

    async def change(self, key, value):
        if key in ("detectors", "detector_delay") and self.settings[key] != value:
            self.detectors.cancel()
            if self.local:
                self.local.cancel()
        update(self, key, value)
        if key not in ("onglet", "detectors", "detector_delay"):
            await self.tick()

    def state(self, key):
        obj = self.hass.states.get(self.entry.data[key])
        return obj.state if obj else "unavailable"

    async def call(self, entity, action):
        if self.stopped or self.alarm.requested() or (
                self.settings.get("fermer_alarme") and self.alarm.triggered()
        ) or not self.settings["simulation_presence"]:
            return
        try:
            await self.hass.services.async_call(entity.split(".")[0], action,
                {"entity_id": entity}, blocking=True)
        except Exception:
            _LOG.exception("Échec de %s sur %s", action, entity)

    async def light(self, key, on):
        if self.state(key) == ("off" if on else "on"):
            await self.call(self.entry.data[key], "turn_on" if on else "turn_off")

    async def tick(self, _now=None):
        if not self.stopped:
            update(self)
        async with self.lock:
            if self.stopped or await self.alarm.reconcile():
                return
            s = self.settings.copy()
            if self.stopped or not s["simulation_presence"] or not valid(s):
                return
            dark = self.hass.states.is_state("sun.sun", "below_horizon")
            opened, lights, rooms, active = schedule(s, dt.now(), dark, self.entry.entry_id)
            for key in lights:
                await self.light(key, True)
            # Never extinguish the last working lamp before confirmation.
            if active and not any(self.state(k) == "on" for k in MAIN):
                for key in MAIN:
                    if key not in lights:
                        await self.light(key, True)
                    if any(self.state(k) == "on" for k in MAIN):
                        break
            for key in MAIN:
                if key not in lights and (not active or any(self.state(k) == "on" for k in lights)):
                    await self.light(key, False)

            covers = self.entry.data["volets"]
            moving = False
            for entity in covers:
                if self.hass.states.is_state(entity, "closed" if opened else "open"):
                    await self.call(entity, "open_cover" if opened else "close_cover")
                moving |= any(self.hass.states.is_state(entity, v) for v in ("open","opening"))
            if not moving:
                rooms.clear()
            for key in ROOMS:
                if key not in rooms:
                    await self.light(key, False)
            if all(self.state(k) == "off" for k in ROOMS if k not in rooms):
                for key in rooms:
                    await self.light(key, True)
