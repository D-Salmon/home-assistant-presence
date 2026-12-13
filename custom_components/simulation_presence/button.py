"""Manual lighting and phone tests."""
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from .base import Setting, platform_setup


class AlarmTestButton(Setting, ButtonEntity):
    async def async_press(self):
        if self.key == "phone_test":
            if not self.rt.detectors.has_phone:
                raise HomeAssistantError("Choisissez un téléphone dans Reconfigurer.")
            try:
                await self.rt.detectors.test_phone()
            except Exception as err:
                raise HomeAssistantError("Échec pour au moins un téléphone. Vérifiez les destinataires dans Reconfigurer.") from err
            return
        try:
            await self.rt.alarm.toggle_test()
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err


async_setup_entry = platform_setup("button", AlarmTestButton)
