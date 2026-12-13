"""Shared local entities."""
from homeassistant.helpers.entity import DeviceInfo
from .entities import DOMAIN, SETTINGS

class Setting:
    _attr_should_poll = False

    def __init__(self, entry, key):
        platform, slug, label, options = SETTINGS[key]
        self.rt = entry.runtime_data
        self.key = key
        self.entity_id = f"{platform}.{slug}"
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Simulation de présence",
            manufacturer="D-Salmon", model="Simulation locale")
        if options:
            self._attr_options = options

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.rt.entities[self.key] = self
        self.async_on_remove(lambda: self.rt.entities.pop(self.key, None))

    @property
    def value(self):
        return self.rt.settings[self.key]

    async def save(self, value):
        await self.rt.change(self.key, value)

def platform_setup(platform, cls):
    async def async_setup_entry(hass, entry, async_add_entities):
        async_add_entities(cls(entry, k) for k, item in SETTINGS.items() if item[0] == platform)
    return async_setup_entry
