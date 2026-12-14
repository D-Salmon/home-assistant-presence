"""Sensor mode, delay and isolation tests using a simulated control panel."""
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

sys.path.append(str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from detectors import Detectors, LIVE


class DetectorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.panel = Obj(state="armed_night", attributes={"supported_features":14})
        self.call = AsyncMock()
        self.pending = []
        self.rt = Obj(
            stopped=False, entities={}, alarm=Obj(panel="alarm_control_panel.demo"),
            settings={"detectors":LIVE, "detector_delay":"0"},
            entry=Obj(data={"sensors_night":["window","both"],"sensors_away":["motion","both"]}),
            hass=Obj(states=Obj(get=lambda key:self.panel),services=Obj(async_call=self.call)))
        self.d = Detectors(self.rt, self.later)

    def later(self, hass, delay, fn):
        self.pending.append((delay,fn))
        return lambda:self.pending.remove((delay,fn))

    async def send(self, key, old="off", new="on"):
        await self.d.event(Obj(data={"entity_id":key,
            "old_state":Obj(state=old) if old else None,
            "new_state":Obj(state=new,attributes={"friendly_name":key})}))

    async def test_independent_lists_and_shared_sensor(self):
        for state, allowed in [("armed_night",{"window","both"}),("armed_away",{"motion","both"}),
                               ("disarmed",set()),("armed_home",set()),("triggered",set()),
                               ("unavailable",set()),("arming",set())]:
            self.panel.state=state
            for key in ["motion","window","both","other"]:
                self.d.cooldown=0
                self.call.reset_mock()
                await self.send(key)
                if key in allowed:
                    self.call.assert_awaited_once_with("alarm_control_panel","alarm_trigger",
                        {"entity_id":self.d.panel},blocking=True)
                else:
                    self.call.assert_not_awaited()

    async def test_ignore_unavailable_and_initial_state(self):
        for old in [None,"unknown","on","unavailable"]:
            await self.send("window",old)
        await self.send("window","on","off")
        self.call.assert_not_awaited()

    async def test_mode_change_cancels_pending_even_if_rearmed(self):
        self.rt.settings["detector_delay"]="10"
        await self.send("window")
        await self.send("both")
        self.assertEqual(len(self.pending),1)
        delay,stale=self.pending[0]
        self.assertEqual(delay,10)
        await self.send(self.d.panel,"armed_night","disarmed")
        await self.send(self.d.panel,"disarmed","armed_night")
        self.assertFalse(self.pending)
        await stale(None)
        self.call.assert_not_awaited()

    async def test_countdown_and_cooldown(self):
        self.rt.settings["detector_delay"]="60"
        await self.send("window")
        self.call.assert_not_awaited()
        await self.pending.pop()[1](None)
        await self.send("both")
        self.call.assert_awaited_once()
        self.assertFalse(self.pending)

    async def test_dry_runs(self):
        self.rt.entry.data["phone"]="mobile_app_demo"
        self.panel.state="disarmed"
        for setting,key,other in [("Test nuit","window","motion"),("Test absence","motion","window")]:
            self.rt.settings["detectors"]=setting
            self.call.reset_mock()
            await self.send(other)
            self.call.assert_not_awaited()
            await self.send(key)
            self.call.assert_awaited_once()
            self.assertEqual(self.call.await_args.args[:2],("notify","mobile_app_demo"))
            self.assertIn(key,self.call.await_args.args[2]["message"])
            self.assertEqual(self.call.await_args.args[2]["data"], {"channel": "Alarme"})

    async def test_disabled_empty_or_unsupported(self):
        self.rt.settings["detectors"]="Désactivés"
        await self.send("window")
        self.rt.settings["detectors"]=LIVE
        self.panel.attributes["supported_features"]=2
        await self.send("window")
        self.panel.attributes["supported_features"]=14
        self.d.groups["night"].clear()
        await self.send("window")
        self.call.assert_not_awaited()

    async def test_recheck_at_deadline(self):
        self.rt.settings["detector_delay"]="5"
        await self.send("window")
        self.panel.state="disarmed"
        await self.pending.pop()[1](None)
        self.call.assert_not_awaited()

    async def test_phone_only(self):
        self.rt.settings["detectors"] = "Désactivés"
        self.rt.entry.data["phone"] = "mobile_app_demo"
        self.d.last = "previous"
        await self.d.test_phone()
        self.call.assert_awaited_once()
        self.assertEqual(self.call.await_args.args[:2], ("notify", "mobile_app_demo"))
        self.assertEqual(self.call.await_args.args[2]["data"], {"channel": "Alarme"})
        self.assertIn("Test de notification", self.call.await_args.args[2]["message"])
        self.assertEqual(self.d.last, "previous")
        self.assertFalse(self.pending)

    async def test_no_phone(self):
        for phone in ("none", "", None, "notify"):
            self.rt.entry.data["phone"] = phone
            with self.assertRaises(ValueError):
                await self.d.test_phone()
        self.call.assert_not_awaited()

    async def test_notification_error(self):
        self.rt.entry.data["phone"] = "mobile_app_demo"
        self.call.side_effect = RuntimeError("offline")
        with self.assertRaises(RuntimeError):
            await self.d.test_phone()
        self.call.assert_awaited_once()

    async def test_many_phones(self):
        self.rt.entry.data["phone"] = ["mobile_app_a", "none", "mobile_app_b", "mobile_app_a"]
        await self.d.report("Test")
        self.assertEqual([c.args[:2] for c in self.call.await_args_list],
                         [("notify", "mobile_app_a"), ("notify", "mobile_app_b")])

    async def test_partial_failure(self):
        self.rt.entry.data["phone"] = ["mobile_app_a", "mobile_app_b"]
        self.call.side_effect = [RuntimeError("offline"), None]
        with self.assertRaises(RuntimeError):
            await self.d.test_phone()
        self.assertEqual(self.call.await_count, 2)
        self.rt.entry.data["phone"] = []
        self.assertFalse(self.d.has_phone)
