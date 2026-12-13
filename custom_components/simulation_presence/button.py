"""Manual lighting test."""
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from .base import Setting, platform_setup


class AlarmTestButton(Setting, ButtonEntity):
    async def async_press(self):
        try:
            await self.rt.alarm.toggle_test()
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err


async_setup_entry = platform_setup("button", AlarmTestButton)
