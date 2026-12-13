"""Presence time platform."""
from homeassistant.components.time import TimeEntity
from .base import Setting, platform_setup
from datetime import time

class PresenceSetting(Setting, TimeEntity):
    @property
    def native_value(self):
        return time.fromisoformat(self.value)

    async def async_set_value(self, value):
        await self.save(value.strftime("%H:%M"))

async_setup_entry = platform_setup("time", PresenceSetting)
