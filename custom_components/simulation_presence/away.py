"""Follow stable panel transitions and keep manual choices between them."""
import logging

_LOG = logging.getLogger(__name__)
_OTHER = {"disarmed", "armed_home", "armed_night", "armed_custom_bypass", "armed_vacation"}


async def notify_change(detectors, enabled, origin):
    status = "activée" if enabled else "désactivée"
    try:
        await detectors.notify_phone(
            f"Simulation de présence {status} · {origin}.",
            title="Simulation de présence", channel="Présence")
    except Exception:
        _LOG.exception("Échec de notification du changement de simulation")


def migrate_options(options):
    result = dict(options)
    if result.get("detectors") == "Somfy + locale":
        result["detectors"] = "Actif · Somfy"
    if result.get("_independent_manual") is not True:
        if result.get("auto_absence") and result.get("_away_state") is True:
            result["simulation_presence"] = False
        result["_independent_manual"] = True
    return result


def active(settings):
    return bool(settings["simulation_presence"] or
                (settings["auto_absence"] and settings.get("_away_state") is True))


def update(rt, key=None, value=None):
    """The manual switch and automatic request never write to one another."""
    settings = rt.settings
    before = active(settings)
    changed = set()
    origin = "Commande Home Assistant"
    if key is not None and settings[key] != value:
        settings[key] = value
        changed.add(key)
    if settings["auto_absence"] and key in (None, "auto_absence"):
        panel = rt.alarm.panel
        if settings.get("_away_panel") != panel:
            settings.update(_away_panel=panel, _away_state=False)
            changed.add("auto_absence")
        state = rt.hass.states.get(panel)
        if state and state.state in _OTHER | {"armed_away"}:
            away = state.state == "armed_away"
            if settings.get("_away_state") != away:
                settings["_away_state"] = away
                changed.add("auto_absence")
                origin = "Mode Absence activé" if away else "Fin du mode Absence"
    elif key == "auto_absence" and not value:
        settings.pop("_away_state", None)
        settings.pop("_away_panel", None)
    enabled = active(settings)
    if before != enabled:
        changed.add("simulation_presence")
    if not changed:
        return
    rt.hass.config_entries.async_update_entry(rt.entry, options=dict(settings))
    for name in changed | {"valid"}:
        if name in rt.entities:
            rt.entities[name].async_write_ha_state()
    if before != enabled and rt.detectors.has_phone:
        rt.hass.async_create_task(notify_change(rt.detectors, enabled, origin))
