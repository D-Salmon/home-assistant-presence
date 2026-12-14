"""Exercise the timer and alarm state transitions without physical devices."""
import asyncio
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.append(str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from alarm import Alarm, DEFAULT_PANEL

class AlarmTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.panel = "triggered"
        self.timers = []
        self.restore = AsyncMock()
        self.command = AsyncMock()
        states = SimpleNamespace(
            is_state=lambda k,v: k==DEFAULT_PANEL and self.panel==v,
            get=lambda k: SimpleNamespace(entity_id=k, state="on" if k=="light.a" else "off"))
        self.rt = SimpleNamespace(
            lock=asyncio.Lock(), stopped=False, entities={}, tick=AsyncMock(),
            settings=dict(alerte=True, restaurer=True, simulation_presence=False,
                          duree_on="1", duree_off="2"),
            entry=SimpleNamespace(data=dict(cuisine="light.a", bureau="light.b", couloir="light.c",
                chambre_1="light.d", chambre_2="light.e", chambre_3="light.f",
                flash_lights=["light.a","light.g","light.g"])),
            hass=SimpleNamespace(states=states,services=SimpleNamespace(async_call=self.command)))
        self.alarm = Alarm(self.rt,self.later,self.restore)

    async def test_alarm_shutters(self):
        self.rt.settings.update(alerte=False, fermer_alarme=True)
        self.rt.entry.data["volets"] = ["cover.a","cover.b","cover.a","cover.gate","cover.closed"]
        self.rt.hass.states.get = lambda k: SimpleNamespace(
            state="closed" if k.endswith("closed") else "open",
            attributes={"device_class":"gate" if k.endswith("gate") else "shutter"})
        self.panel = "armed_away"
        self.assertFalse(await self.alarm.reconcile())
        self.command.assert_not_awaited()
        self.panel = "triggered"
        for _ in range(2):
            self.assertTrue(await self.alarm.reconcile())
        self.assertEqual([x.args[2]["entity_id"] for x in self.command.await_args_list],
                         ["cover.a","cover.b"])
        self.panel = "disarmed"
        self.assertFalse(await self.alarm.reconcile())
        self.assertEqual(self.command.await_count,2)
        self.panel = "triggered"
        await self.alarm.reconcile()
        self.assertEqual(self.command.await_count,4)

    def later(self, hass, delay, callback):
        self.timers.append((delay,callback))
        return lambda: self.timers.remove((delay,callback))

    async def test_sequence_and_restore(self):
        self.assertTrue(await self.alarm.reconcile())
        await self.alarm.reconcile()
        self.assertEqual(len(self.timers),1)
        self.command.assert_awaited_once_with("light","turn_on",{"entity_id":["light.a", "light.g"]},blocking=True)
        delay,callback=self.timers.pop()
        self.assertEqual(delay,1)
        await callback(None)
        self.assertEqual(self.command.await_args.args[1],"turn_off")
        delay,late=self.timers[0]
        self.assertEqual(delay,2)
        self.panel="disarmed"
        self.assertFalse(await self.alarm.reconcile())
        self.assertFalse(self.timers)
        self.restore.assert_awaited_once()
        self.assertEqual([x.state for x in self.restore.await_args.args[1]],["on", "off"])
        await late(None)
        self.assertEqual(self.command.await_count,2)

    async def test_empty_or_missing_selection_uses_six(self):
        for extra in (None, []):
            self.rt.entry.data.pop("flash_lights", None)
            if extra is not None:
                self.rt.entry.data["flash_lights"] = extra
            await self.alarm.reconcile()
            self.assertEqual(self.command.await_args.args[2]["entity_id"],
                             ["light."+k for k in "abcdef"])
            await self.alarm.finish()

    async def test_mixed_lights_and_switches(self):
        self.rt.entry.data["flash_lights"] = ["switch.bureau","light.a","switch.bureau"]
        await self.alarm.reconcile()
        for action in ("turn_on", "turn_off"):
            if action == "turn_off":
                await self.timers.pop()[1](None)
            self.command.assert_any_await("switch", action, {"entity_id":["switch.bureau"]}, blocking=True)
            self.command.assert_any_await("light", action, {"entity_id":["light.a"]}, blocking=True)
        self.panel = "disarmed"
        await self.alarm.reconcile()
        self.assertEqual([s.entity_id for s in self.restore.await_args.args[1]], ["switch.bureau","light.a"])

    async def test_no_alarm(self):
        for state in ("unknown","unavailable","pending","armed_away","armed_home","disarmed"):
            self.panel=state
            self.assertFalse(await self.alarm.reconcile())
        self.panel="triggered"
        self.rt.settings["alerte"]=False
        self.assertFalse(await self.alarm.reconcile())
        self.command.assert_not_awaited()

    async def test_stop_on_loss(self):
        await self.alarm.reconcile()
        self.panel="unavailable"
        await self.timers.pop()[1](None)
        self.restore.assert_awaited_once()
        self.assertFalse(self.timers)

    async def test_disable_and_no_restore(self):
        await self.alarm.reconcile()
        self.rt.settings.update(alerte=False,restaurer=False)
        self.assertFalse(await self.alarm.reconcile())
        self.restore.assert_not_awaited()
        self.assertFalse(self.timers)

    async def test_manual_timeout_without_alarm(self):
        self.panel = "disarmed"
        self.rt.settings.update(alerte=False, restaurer=False, duree_on="1", duree_off="1")
        await self.alarm.toggle_test()
        self.assertTrue(self.alarm.testing)
        timeout, cb = self.timers.pop(0)
        self.assertEqual(timeout, 6)
        for _ in range(5):
            delay, pulse = self.timers.pop()
            self.assertEqual(delay, 1)
            await pulse(None)
        await cb(None)
        self.assertFalse(self.timers)
        self.assertFalse(self.alarm.testing)
        self.restore.assert_awaited_once()
        self.rt.tick.assert_awaited_once()
        self.assertEqual([x.args[1] for x in self.command.await_args_list],
                         ["turn_on", "turn_off"]*3)
        self.assertTrue(all(x.args[0]=="light" for x in self.command.await_args_list))

    async def test_second_press(self):
        self.panel = "armed_away"
        await self.alarm.toggle_test()
        await self.alarm.toggle_test()
        self.assertFalse(self.timers)
        self.restore.assert_awaited_once()
        self.rt.tick.assert_awaited_once()

    async def test_real_alert_preempts_test(self):
        with self.assertRaises(ValueError):
            await self.alarm.toggle_test()
        self.panel = "disarmed"
        await self.alarm.toggle_test()
        stale = self.timers[0][1]
        self.panel = "triggered"
        self.assertTrue(await self.alarm.reconcile())
        await stale(None)
        self.assertFalse(self.alarm.testing)
        self.assertTrue(self.alarm.requested())
        self.assertEqual(len(self.timers),1)
        self.assertIsNotNone(self.alarm.snapshot)

    async def test_half_second_timing(self):
        for manual in (False, True):
            self.rt.settings.update(duree_on="0.5", duree_off="0.5")
            if manual:
                self.panel = "disarmed"
                await self.alarm.toggle_test()
            else:
                await self.alarm.reconcile()
            for _ in range(11):
                delay, callback = self.timers.pop()
                self.assertEqual(delay, 0.5)
                await callback(None)
            self.assertEqual(self.command.await_count, 12)
            self.command.reset_mock()
            await self.alarm.finish()
            self.assertFalse(self.timers)

class SirenTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        AlarmTests.setUp(self)
        self.rt.settings["alerte"] = False
        self.rt.entry.data["sirens"] = ["siren.a", "siren.b", "siren.a", "siren.busy", "switch.c"]
        self.rt.hass.states.get = lambda k: SimpleNamespace(
            state="on" if k=="siren.busy" else "off", entity_id=k,
            attributes={"supported_features":19 if k=="siren.a" else 3})

    later = AlarmTests.later

    async def test_group(self):
        await self.alarm.reconcile()
        await self.alarm.reconcile()
        self.assertEqual(self.command.await_count, 2)
        self.assertEqual({c.args[2]["entity_id"] for c in self.command.await_args_list}, {"siren.a","siren.b"})
        self.assertEqual(sum(c.args[2].get("duration",0) for c in self.command.await_args_list),60)
        self.panel = "disarmed"
        await self.alarm.reconcile()
        self.assertFalse(self.timers)
        self.assertEqual([c.args[1] for c in self.command.await_args_list],["turn_on"]*2+["turn_off"]*2)

    async def test_limit(self):
        await self.alarm.reconcile()
        delay, callback = self.timers.pop()
        self.assertEqual(delay,60)
        await callback(None)
        await self.alarm.reconcile()
        self.assertEqual(self.command.await_count,4)

    async def test_lights_only(self):
        self.panel = "disarmed"
        await self.alarm.toggle_test()
        self.assertTrue(all(c.args[0]=="light" for c in self.command.await_args_list))
