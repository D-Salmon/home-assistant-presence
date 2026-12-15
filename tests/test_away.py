"""Exercise automatic and manual presence with simulated mobile services."""
import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import AsyncMock, Mock

sys.path.append(str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from away import update, active, migrate_options
from detectors import Detectors
from planner import DEFAULTS


class AwayTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tasks = []
        self.panel = Obj(state="disarmed")
        self.call = AsyncMock()
        self.rt = Obj(
            alarm=Obj(panel="alarm_control_panel.demo"), settings=DEFAULTS.copy(),
            entry=Obj(data={"phone": ["mobile_app_a", "mobile_app_b", "mobile_app_a"]}),
            entities={"simulation_presence": Mock()},
            hass=Obj(states=Obj(get=lambda _: self.panel), config_entries=Mock(),
                     services=Obj(async_call=self.call),
                     async_create_task=lambda coro: self.tasks.append(asyncio.create_task(coro))))
        self.rt.detectors = Detectors(self.rt, None)

    async def asyncTearDown(self):
        await asyncio.gather(*self.tasks)

    def check(self, state, expected):
        self.panel.state = state
        update(self.rt)
        self.assertEqual(active(self.rt.settings), expected)

    async def test_transitions(self):
        self.check("armed_away", False)
        update(self.rt, "auto_absence", True)
        for state in ("armed_away", "pending", "triggered", "unknown", "unavailable",
                      "armed_away", "disarming"):
            self.check(state, True)
        self.check("armed_night", False)
        self.check("disarmed", False)
        await asyncio.gather(*self.tasks)
        self.assertEqual(self.call.await_count, 4)
        for call in self.call.await_args_list:
            self.assertEqual(call.args[2]["data"], {"channel": "Présence"})
        self.assertEqual(self.rt.entities["simulation_presence"].async_write_ha_state.call_count, 2)
        self.assertTrue(all(c.args[0]=="notify" for c in self.call.await_args_list))
        self.assertIn("Mode Absence", self.call.await_args_list[0].args[2]["message"])
        self.assertIn("désactivée", self.call.await_args_list[-1].args[2]["message"])

    async def test_manual_restart(self):
        update(self.rt, "auto_absence", True)
        self.check("armed_away", True)
        self.assertFalse(self.rt.settings["simulation_presence"])
        self.rt.settings = self.rt.hass.config_entries.async_update_entry.call_args.kwargs["options"].copy()
        self.check("armed_away", True)
        self.assertFalse(self.rt.settings["simulation_presence"])
        update(self.rt, "simulation_presence", True)
        self.check("disarmed", True)
        self.assertTrue(self.rt.settings["simulation_presence"])
        update(self.rt, "simulation_presence", False)
        self.check("disarmed", False)
        self.assertEqual(len(self.tasks), 2)

    async def test_offline_then_disarm(self):
        update(self.rt, "auto_absence", True)
        self.check("armed_away", True)
        self.check("unavailable", True)
        self.assertFalse(self.rt.settings["simulation_presence"])
        self.check("disarmed", False)
        self.assertEqual(len(self.tasks), 2)

    def test_migration(self):
        old = dict(simulation_presence=True, auto_absence=True, _away_state=True,
                   detectors="Somfy + locale")
        new = migrate_options(old)
        self.assertTrue(active(new))
        self.assertFalse(new["simulation_presence"])
        self.assertEqual(new["detectors"],"Actif · Somfy")
        new["simulation_presence"]=True
        self.assertEqual(migrate_options(new), new)

    async def test_manual_only(self):
        update(self.rt, "simulation_presence", True)
        self.check("disarmed", True)
        update(self.rt, "simulation_presence", False)
        await asyncio.gather(*self.tasks)
        self.assertEqual(self.call.await_count, 4)
        for call in self.call.await_args_list:
            self.assertEqual(call.args[2]["data"], {"channel": "Présence"})
        self.assertTrue(all("Home Assistant" in c.args[2]["message"] for c in self.call.await_args_list))

    async def test_no_phone_and_disable_following(self):
        self.rt.entry.data["phone"] = []
        update(self.rt, "auto_absence", True)
        self.check("armed_night", False)
        self.check("armed_away", True)
        update(self.rt, "auto_absence", False)
        self.check("disarmed", False)
        self.assertFalse(self.tasks)
