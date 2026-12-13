"""Presence switch platform."""
from homeassistant.components.switch import SwitchEntity
from .base import Setting, platform_setup


class PresenceSetting(Setting, SwitchEntity):
    @property
    def is_on(self):
        return self.value

    async def async_turn_on(self, **kwargs):
        await self.save(True)

    async def async_turn_off(self, **kwargs):
        await self.save(False)

async_setup_entry = platform_setup("switch", PresenceSetting)
