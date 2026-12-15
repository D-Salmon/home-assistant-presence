"""Local device selection."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig
from homeassistant.helpers import config_validation as cv
from .detectors import phone_targets
from .entities import DOMAIN
from .alarm import DEFAULT_PANEL
from .master import follow_update
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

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
            data = dict(data)
            previous = entry.data.get("_follow", self.hass.data.get(DOMAIN)) if entry else None
            pin_error = follow_update(data, previous)
            if pin_error:
                errors["base"] = pin_error
            elif len({data[k] for k in ("cuisine","bureau","couloir","chambre_1","chambre_2","chambre_3")}) != 6 or not data["volets"]:
                errors["base"] = "duplicate"
            elif entry and entry.options.get("detectors") == "Somfy + locale" and not data.get("local_panel"):
                errors["base"] = "local_panel"
            elif data.get("local_panel") and (len(data["local_panel"]) != 1
                    or data["alarme"] in data["local_panel"]):
                errors["base"] = "local_panel"
            elif entry:
                data.setdefault("local_panel", [])
                for key in ("flash_lights","sirens","sensors_night","sensors_away"):
                    data.setdefault(key, [])
                data.setdefault("phone", [])
                return self.async_update_reload_and_abort(entry, data_updates=data)
            else:
                return self.async_create_entry(title="Simulation de présence", data=data)
        registry = er.async_get(self.hass)
        excluded = [item.entity_id for item in registry.entities.values()
                    if item.platform == DOMAIN]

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
        saved = phone_targets(entry.data.get("phone")) if entry else []
        phones = {}
        for service in self.hass.services.async_services().get("notify", {}):
            if service.startswith("mobile_app_"):
                phones[service] = service.removeprefix("mobile_app_").replace("_", " ")
        for service in saved:
            phones.setdefault(service, service)
        def sensors(key):
            return vol.Optional(key, default=list(entry.data.get(key, [])) if entry else [])
        schema = schema.extend({
            required("volets"): EntitySelector(EntitySelectorConfig(domain="cover", multiple=True)),
            vol.Required("alarme", default=entry.data.get("alarme", DEFAULT_PANEL) if entry else DEFAULT_PANEL): EntitySelector(
                EntitySelectorConfig(domain="alarm_control_panel")),
            sensors("local_panel"): EntitySelector(EntitySelectorConfig(
                domain="alarm_control_panel", multiple=True)),
            vol.Optional("alarmo_pin"): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Optional("clear_pin", default=False): bool,
            sensors("sirens"): EntitySelector(EntitySelectorConfig(domain="siren", multiple=True)),
            sensors("flash_lights"): lighting(multiple=True),
            sensors("sensors_night"): EntitySelector(EntitySelectorConfig(
                domain="binary_sensor", exclude_entities=excluded, multiple=True)),
            sensors("sensors_away"): EntitySelector(EntitySelectorConfig(
                domain="binary_sensor", exclude_entities=excluded, multiple=True)),
            vol.Optional("phone", default=saved): cv.multi_select(phones),
        })
        suggested = dict(data or ({**entry.data, "phone": saved} if entry else {}))
        suggested.pop("_follow", None)
        return self.async_show_form(step_id=step, errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, suggested))
