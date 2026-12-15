"""Exercise the actual switch and runtime with a simulated Home Assistant."""
from datetime import datetime
from importlib import import_module
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import AsyncMock, Mock, patch


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        modules = {"homeassistant." + name: Mock() for name in (
            "components.frontend", "components.http", "const", "helpers.event",
            "helpers.state", "helpers.entity", "util")}
        modules["homeassistant.components.switch"] = Obj(SwitchEntity=object)
        modules["homeassistant.util"].dt.now.return_value = datetime(2026, 12, 15, 19, 59)
        with patch.dict(sys.modules, modules), patch.object(
            sys, "path", [str(Path(__file__).resolve().parents[1]/"custom_components"), *sys.path]
        ):
            integration = import_module("simulation_presence")
            switch = import_module("simulation_presence.switch")
        self.panel = Obj(state="disarmed")
        self.calls = AsyncMock()
        hass = Obj(config_entries=Mock(), services=Obj(async_call=self.calls),
                   states=Obj(get=lambda key: self.panel if key=="alarm_control_panel.demo" else Obj(state="off"),
                              is_state=lambda key, state: key=="sun.sun" and state=="below_horizon"))
        data = {k:"light."+k for k in integration.MAIN+integration.ROOMS}
        data.update(alarme="alarm_control_panel.demo",volets=[])
        entry = Obj(entry_id="demo", options={}, data=data)
        self.rt = entry.runtime_data = integration.Runtime(hass, entry)
        self.manual = switch.PresenceSetting(entry,"simulation_presence")
        self.auto = switch.PresenceSetting(entry,"auto_absence")

    async def test_switch_turn_on_evening(self):
        await self.manual.async_turn_on()
        self.calls.assert_any_await("light","turn_on",{"entity_id":"light.cuisine"},blocking=True)
        self.calls.reset_mock()
        await self.manual.async_turn_off()
        self.calls.assert_not_awaited()

    async def test_automatic_schedule_without_manual_switch(self):
        await self.rt.tick()
        self.calls.assert_not_awaited()
        self.panel.state="armed_away"
        await self.auto.async_turn_on()
        self.assertFalse(self.manual.is_on)
        self.assertTrue(self.manual.extra_state_attributes["simulation_active"])
        self.calls.assert_any_await("light","turn_on",{"entity_id":"light.cuisine"},blocking=True)
        self.panel.state="disarmed"
        await self.rt.tick()
        self.assertFalse(self.manual.extra_state_attributes["simulation_active"])
