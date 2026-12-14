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
        if self.key == "detectors" and option == "Somfy + locale":
            local = self.rt.alarm.local_panel
            panel = self.rt.hass.states.get(local) if local else None
            if (not panel or not panel.attributes.get("code_format")
                    or not (panel.attributes.get("supported_features", 0) & 8)):
                raise ValueError("Configurez une centrale locale avec PIN et déclenchement.")
        await self.save(option)

async_setup_entry = platform_setup("select", PresenceSetting)
