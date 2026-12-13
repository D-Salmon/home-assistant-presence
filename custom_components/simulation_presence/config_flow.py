"""Local device selection."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig
from .entities import DOMAIN
from .alarm import DEFAULT_PANEL

class PresenceFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return self._form("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return self._form("reconfigure", user_input, self._get_reconfigure_entry())

    def _form(self, step, data, entry=None):
        errors = {}
        if data:
            if len({v for k,v in data.items() if k not in ("volets", "alarme", "flash_lights")}) != 6 or not data["volets"]:
                errors["base"] = "duplicate"
            elif entry:
                data.setdefault("flash_lights", [])
                return self.async_update_reload_and_abort(entry, data_updates=data)
            else:
                return self.async_create_entry(title="Simulation de présence", data=data)
        registry = er.async_get(self.hass)
        excluded = [item.entity_id for item in registry.entities.values()
                    if item.platform == DOMAIN and item.entity_id.startswith("switch.")]

        def lighting(multiple=False):
            return EntitySelector(EntitySelectorConfig(
                filter=[{"domain": "light"}, {"domain": "switch"}],
                exclude_entities=excluded, multiple=multiple))

        def required(key):
            if entry and key in entry.data:
                return vol.Required(key, default=entry.data[key])
            return vol.Required(key)

        schema = vol.Schema({
            required(key): lighting()
            for key in ("cuisine","bureau","couloir","chambre_1","chambre_2","chambre_3")
        })
        schema = schema.extend({
            required("volets"): EntitySelector(EntitySelectorConfig(domain="cover", multiple=True)),
            vol.Required("alarme", default=entry.data.get("alarme", DEFAULT_PANEL) if entry else DEFAULT_PANEL): EntitySelector(
                EntitySelectorConfig(domain="alarm_control_panel")),
            vol.Optional("flash_lights"): lighting(multiple=True),
        })
        return self.async_show_form(step_id=step, errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, data or (entry.data if entry else {})))
