"""Presence binary_sensor platform."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from .base import Setting, platform_setup
from .planner import valid

class PresenceSetting(Setting, BinarySensorEntity):
    @property
    def is_on(self):
        return valid(self.rt.settings)

async_setup_entry = platform_setup("binary_sensor", PresenceSetting)
