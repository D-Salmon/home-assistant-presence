"""Exercise two independent panels without any network or physical devices."""
import asyncio
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

sys.path.append(str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from alarm import Alarm
from detectors import Detectors, LIVE, PARALLEL


class ParallelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.remote = "alarm_control_panel.remote"
        self.local = "alarm_control_panel.local"
        self.states = {
            key: Obj(state="armed_night", attributes={"supported_features": 14, "code_format": "number"})
            for key in (self.local, self.remote)
        }
        self.calls = AsyncMock()
        self.pending = []

        def later(hass, delay, action):
            self.pending.append(action)
            return lambda: self.pending.remove(action)

        self.rt = Obj(
            settings=dict(detectors=PARALLEL, detector_delay="0", alerte=False, fermer_alarme=True),
            entry=Obj(data=dict(alarme=self.remote, local_panel=[self.local],
                                sensors_night=["contact"], sensors_away=["motion"],
                                volets=["cover.a"], sirens=["siren.a"])),
            hass=Obj(states=Obj(get=self.states.get, is_state=lambda k,v:
                     k in self.states and self.states[k].state == v), services=Obj(async_call=self.calls)),
            stopped=False, entities={}, lock=asyncio.Lock())
        self.rt.alarm = Alarm(self.rt, later, AsyncMock())
        self.listeners = [Detectors(self.rt, later, local=local) for local in (False, True)]

    async def send(self, key, old="off", new="on"):
        event = Obj(data=dict(entity_id=key, old_state=Obj(state=old),
                              new_state=Obj(state=new, attributes={})))
        await asyncio.gather(*(d.event(event) for d in self.listeners if key in d.watch))

    def targets(self):
        return [c.args[2]["entity_id"] for c in self.calls.await_args_list]

    async def test_parallel(self):
        await self.send("contact")
        self.assertCountEqual(self.targets(), [self.local,self.remote])

    async def test_somfy_missing(self):
        del self.states[self.remote]
        await self.send("contact")
        self.assertEqual(self.targets(), [self.local])

    async def test_disconnect_during_delay(self):
        self.rt.settings["detector_delay"]="10"
        await self.send("contact")
        self.states[self.remote].state="unavailable"
        await self.send(self.remote,"armed_night","unavailable")
        self.assertEqual(len(self.pending),1)
        await self.pending.pop()(None)
        self.assertEqual(self.targets(),[self.local])

    async def test_disarm_local_does_not_cancel_somfy(self):
        self.rt.settings["detector_delay"]="10"
        await self.send("contact")
        self.states[self.local].state="disarmed"
        await self.send(self.local,"armed_night","disarmed")
        await self.pending.pop()(None)
        self.assertEqual(self.targets(),[self.remote])

    async def test_modes_independent(self):
        self.states[self.local].state="armed_away"
        await self.send("contact")
        self.assertEqual(self.targets(),[self.remote])
        await self.send("motion")
        self.assertEqual(self.targets(),[self.remote,self.local])

    async def test_legacy_and_tests(self):
        for mode in ("Test nuit","Test absence","Désactivés",LIVE):
            self.rt.settings["detectors"]=mode
            await self.send("contact")
        self.assertEqual(self.targets(),[self.remote])

    async def test_shared_outputs(self):
        self.states["siren.a"]=Obj(state="off",attributes={"supported_features":3})
        self.states["cover.a"]=Obj(state="open",attributes={"device_class":"shutter"})
        self.states[self.remote].state="unavailable"
        for panel,state in [(self.local,"triggered"),(self.remote,"triggered"),
                            (self.local,"disarmed"),(self.remote,"disarmed")]:
            self.states[panel].state=state
            await self.rt.alarm.reconcile()
        self.assertEqual([c.args[1] for c in self.calls.await_args_list],
                         ["close_cover","turn_on","turn_off"])
