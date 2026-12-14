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


def update(rt, key=None, value=None):
    """Commit switch and panel memory together before any asynchronous work."""
    settings = rt.settings
    before = settings["simulation_presence"]
    changed = set()
    origin = "Commande Home Assistant"
    if key is not None and settings[key] != value:
        settings[key] = value
        changed.add(key)
        if key == "auto_absence":
            settings.pop("_away_state", None)
            settings.pop("_away_panel", None)
    if settings["auto_absence"] and key in (None, "auto_absence"):
        panel = rt.alarm.panel
        state = rt.hass.states.get(panel)
        if state and state.state in _OTHER | {"armed_away"}:
            away = state.state == "armed_away"
            previous = settings.get("_away_state") if settings.get("_away_panel") == panel else None
            if previous != away:
                settings.update(_away_state=away, _away_panel=panel)
                changed.add("auto_absence")
                if away or previous is True:
                    settings["simulation_presence"] = away
                    origin = "Mode Absence activé" if away else "Fin du mode Absence"
    enabled = settings["simulation_presence"]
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
