"""Standard library tests independent of Home Assistant."""
import sys
import unittest
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"custom_components"/"simulation_presence"))
from planner import DEFAULTS, schedule, valid

class ScheduleTests(unittest.TestCase):
    def plan(self, minute, day=7, dark=True, **settings):
        now = datetime(2026,12,day) + timedelta(minutes=minute)
        return schedule(DEFAULTS | settings, now, dark, "demo")

    def test_weekend(self):
        for day in range(7,14):
            start, end = (510,1350) if day >= 12 else (420,1260)
            for t in (start-1,start,end-1,end):
                self.assertEqual(self.plan(t,day,marge="0",we_fermeture="22:30")[0], start<=t<end)

    def test_constraints(self):
        for day in range(1,29):
            for t in range(1440):
                opened, lights, rooms, active = self.plan(t,day)
                self.assertLessEqual(len(rooms),2)
                if not opened:
                    self.assertFalse(rooms)
                if active:
                    self.assertTrue(lights)
                    self.assertEqual("couloir" in lights, not lights.intersection({"cuisine","bureau"}))
                if 1140<=t<1230:
                    self.assertIn("cuisine",lights)
                if 540<=t<1260:
                    self.assertTrue(opened)

    def test_daylight(self):
        self.assertFalse(self.plan(1100,dark=False)[3])
        self.assertTrue(self.plan(1100,dark=False,avant_crepuscule=True)[3])
        self.assertIn("cuisine",self.plan(1200,dark=False)[1])

    def test_rooms(self):
        for start in (420,1080):
            rooms=[self.plan(t,marge="0")[2] for t in range(start,start+30,5)]
            self.assertTrue(all(a!=b for a,b in zip(rooms,rooms[1:])))
        self.assertFalse(self.plan(450,marge="0")[2])
        self.assertFalse(self.plan(1260,marge="0")[2])

    def test_validation(self):
        self.assertTrue(valid(DEFAULTS))
        self.assertFalse(valid(DEFAULTS | {"fin":"19:30"}))
        self.assertFalse(valid(DEFAULTS | {"we_fermeture":"08:00"}))
