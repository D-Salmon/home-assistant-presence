from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock

sys.path.append(str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from master import Master, follow_update


class PinTests(unittest.TestCase):
    def setUp(self):
        self.data = {"alarme":"main", "local_panel":["local"]}

    def test_save_replace_and_keep(self):
        previous = None
        for pin in ("0012", "3456"):
            form = dict(self.data, alarmo_pin=pin)
            self.assertIsNone(follow_update(form, previous))
            self.assertNotIn("alarmo_pin",form)
            previous = form["_follow"]
            self.assertEqual(previous["local_code"],pin)
        self.assertIsNone(follow_update(self.data,previous))
        self.assertNotIn("_follow",self.data)

    def test_clear_and_change_pair(self):
        for edits in (dict(clear_pin=True),dict(alarme="other"),dict(local_panel=["other"])):
            form = self.data | edits
            follow_update(form,dict(master_panel="main",local_panel="local"))
            self.assertEqual(form["_follow"],{})

    def test_invalid(self):
        for edits in (dict(clear_pin=True),dict(local_panel=[]),dict(alarmo_pin="abcd")):
            form = dict(self.data,alarmo_pin="0123") | edits
            self.assertTrue(follow_update(form,None))
            self.assertNotIn("alarmo_pin",form)
            self.assertNotIn("_follow",form)


class MasterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.call = AsyncMock()
        self.states = {}
        self.config = dict(master_panel="main", local_panel="local", local_code="dummy")
        self.rt = Obj(stopped=False, detectors=Obj(refresh=Mock()),
                      settings={"detectors":"Somfy + locale"},
                      alarm=Obj(panel="main",local_panel="local"),
                      hass=Obj(is_running=True,states=Obj(get=self.states.get),
                               services=Obj(async_call=self.call)))
        self.master = Master(self.rt,self.config)

    async def send(self, old, new, local="armed_away", entity="main", stale=False):
        def state(value):
            return Obj(state=value, attributes={"supported_features":14},last_changed=42)
        self.states["local"]=state(local)
        self.states["main"]=state(new)
        if stale:
            self.states["main"].last_changed=43
        await self.master.event(Obj(data=dict(entity_id=entity,old_state=state(old) if old else None,
                                              new_state=state(new))))

    async def test_master_modes(self):
        for mode, service in (("armed_night","alarm_arm_night"),("armed_away","alarm_arm_away"),
                              ("disarmed","alarm_disarm")):
            self.call.reset_mock()
            old="armed_away" if mode=="disarmed" else "disarmed"
            await self.send(old,mode,old)
            self.call.assert_awaited_once_with("alarm_control_panel",service,
                {"entity_id":"local","code":"dummy"},blocking=True)

    async def test_no_replay_or_reverse(self):
        for old in (None,"unavailable","unknown","disarmed"):
            await self.send(old,"disarmed")
        await self.send("armed_night","disarmed",entity="local")
        await self.send("armed_night","disarmed",stale=True)
        await self.send("armed_night","disarmed","disarmed")
        await self.send("armed_night","armed_away","triggered")
        self.rt.hass.is_running=False
        await self.send("armed_night","disarmed")
        self.call.assert_not_awaited()

    async def test_explicit_pair_and_mode(self):
        self.assertFalse(Master(self.rt,{}).enabled)
        self.assertFalse(Master(self.rt,self.config | {"local_panel":"other"}).enabled)
        self.rt.settings["detectors"]="Test nuit"
        await self.send("armed_night","disarmed")
        self.call.assert_not_awaited()

    async def test_failure_no_retry(self):
        self.call.side_effect=ValueError("rejected")
        with self.assertLogs("master",level="WARNING"):
            await self.send("armed_night","disarmed")
        self.assertTrue(self.master.issue)
        self.call.assert_awaited_once()
