"""Shared local entities."""
from homeassistant.helpers.entity import DeviceInfo
from .entities import DOMAIN, SETTINGS

VERSION = "2.1.1"

ICONS = {
    "auto_absence": "mdi:shield-home",
    "simulation_presence": "mdi:home-clock",
    "detectors": "mdi:motion-sensor",
    "detector_delay": "mdi:timer-outline",
    "phone_test": "mdi:cellphone-message",
    "test": "mdi:lightbulb-alert",
    "fermer_alarme": "mdi:window-shutter",
    "alerte": "mdi:alarm-light",
    "restaurer": "mdi:restore",
    "avant_crepuscule": "mdi:weather-sunset",
    "marge": "mdi:shuffle-variant",
    "valid": "mdi:calendar-check",
    "onglet": "mdi:tab",
}

class Setting:
    _attr_should_poll = False

    def __init__(self, entry, key):
        platform, slug, label, options = SETTINGS[key]
        self.rt = entry.runtime_data
        self.key = key
        self.entity_id = f"{platform}.{slug}"
        self._attr_name = label
        if key in ICONS:
            self._attr_icon = ICONS[key]
        elif "volets" in key or "fermeture" in key:
            self._attr_icon = "mdi:window-shutter"
        elif key.startswith("chambres_"):
            self._attr_icon = "mdi:bed"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Simulation de présence",
            manufacturer="D-Salmon", model="Simulation locale", sw_version=VERSION)
        if options:
            self._attr_options = options

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.rt.entities[self.key] = self
        self.async_on_remove(lambda: self.rt.entities.pop(self.key, None))

    @property
    def extra_state_attributes(self):
        attrs = {"simulation_presence_key": self.key}
        if self.key == "simulation_presence":
            attrs["presence_entry_id"] = self.rt.entry.entry_id
        if self.key == "detectors":
            detectors = self.rt.detectors
            attrs.update(night_count=len(detectors.groups["night"]),
                         away_count=len(detectors.groups["away"]),
                         panel=detectors.panel, last_detection=detectors.last,
                         master_configured=self.rt.master.configured,
                         master_enabled=self.rt.master.enabled,
                         master_issue=self.rt.master.issue,
                         local_panel=self.rt.alarm.local_panel,
                         local_detection=self.rt.local.last if self.rt.local else "")
        if self.key == "phone_test":
            attrs["phone_configured"] = self.rt.detectors.has_phone
        if self.key == "test":
            attrs["siren_count"] = len(set(self.rt.entry.data.get("sirens", [])))
            attrs["explicit_lights"] = len(set(self.rt.entry.data.get("flash_lights") or []))
            attrs["test_active"] = self.rt.alarm.testing
        return attrs

    @property
    def value(self):
        return self.rt.settings[self.key]

    async def save(self, value):
        await self.rt.change(self.key, value)

def platform_setup(platform, cls):
    async def async_setup_entry(hass, entry, async_add_entities):
        async_add_entities(cls(entry, k) for k, item in SETTINGS.items() if item[0] == platform)
    return async_setup_entry
