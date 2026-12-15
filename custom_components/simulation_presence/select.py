"""Presence select platform."""
from homeassistant.components.select import SelectEntity
from .base import Setting, platform_setup


class PresenceSetting(Setting, SelectEntity):
    @property
    def current_option(self):
        return self.value

    async def async_select_option(self, option):
        if option not in self.options:
            raise ValueError(option)
        await self.save(option)

async_setup_entry = platform_setup("select", PresenceSetting)
