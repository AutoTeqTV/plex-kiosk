import json
import os
import unittest
from unittest.mock import patch
from kiosk import Config, Watchdog, TV, PLEX_ID


class FakeTV:
    power_state = "on"
    status = {"running": False, "visible": False}
    def __init__(self):
        self.launches = 0
        self.fail = False
        self.powers = []
        self.launch_result = True
    def power(self):
        if self.fail:
            raise TimeoutError()
        return self.powers.pop(0) if self.powers else self.power_state
    def app(self):
        return self.status
    def launch(self):
        self.launches += 1
        return self.launch_result


class Tests(unittest.TestCase):
    def setUp(self):
        self.tv = FakeTV()
        self.now = 0
        self.w = Watchdog(self.tv, Config("192.0.2.1"), lambda: self.now)
    def ticks(self, count=2):
        for _ in range(count):
            self.w.tick()
    def test_two_misses(self):
        self.ticks(1)
        self.assertEqual(self.tv.launches, 0)
        self.ticks(1)
        self.assertEqual(self.tv.launches, 1)
    def test_active(self):
        self.tv.status = {"running": True, "visible": True}
        self.ticks(5)
        self.assertEqual(self.tv.launches, 0)
    def test_running_hidden(self):
        self.tv.status = {"running": True, "visible": False}
        self.ticks()
        self.assertEqual(self.tv.launches, 1)
    def test_off(self):
        self.tv.power_state = "standby"
        self.ticks(5)
        self.assertEqual(self.tv.launches, 0)
    def test_unknown_power(self):
        self.tv.power_state = None
        self.ticks(5)
        self.assertEqual(self.tv.launches, 0)
    def test_power_recheck(self):
        self.tv.powers = ["on", "on", "standby"]
        self.ticks()
        self.assertEqual(self.tv.launches, 0)
    def test_network_recovery(self):
        self.ticks(1)
        self.tv.fail = True
        self.ticks()
        self.tv.fail = False
        self.ticks(1)
        self.assertEqual(self.tv.launches, 0)
        self.ticks(1)
        self.assertEqual(self.tv.launches, 1)
    def test_cooldown(self):
        self.ticks(10)
        self.assertEqual(self.tv.launches, 1)
        self.now = 12
        self.ticks()
        self.assertEqual(self.tv.launches, 2)
    def test_failed_launch_cooldown(self):
        self.tv.launch_result = False
        self.ticks(10)
        self.assertEqual(self.tv.launches, 1)
    def test_uncertain(self):
        self.tv.status = {"running": False, "visible": "false"}
        self.ticks(5)
        self.assertEqual(self.tv.launches, 0)
    def test_observe(self):
        self.w = Watchdog(self.tv, Config("192.0.2.1", mode="observe"))
        self.ticks(10)
        self.assertEqual(self.tv.launches, 0)
    def test_config(self):
        with patch.dict(os.environ, {"TV_IP":"192.0.2.1"}, clear=True):
            self.assertEqual(Config.load().interval, 2)
        for bad in ("nan", "inf", "0"):
            with patch.dict(os.environ, {"TV_IP":"192.0.2.1", "POLL_INTERVAL":bad}, clear=True):
                with self.assertRaises(ValueError): Config.load()
    def test_api_paths(self):
        tv = TV(Config("192.0.2.1"))
        with patch.object(tv, "request", side_effect=[{"device":{"PowerState":"on"}}, {"id":PLEX_ID}, True]) as req:
            self.assertEqual(tv.power(), "on")
            self.assertEqual(tv.app()["id"], PLEX_ID)
            self.assertIs(tv.launch(), True)
            self.assertEqual([c.args for c in req.call_args_list], [("/",), ("/applications/"+PLEX_ID,), ("/applications/"+PLEX_ID,"POST")])
    def test_wrong_app_id(self):
        tv = TV(Config("192.0.2.1"))
        with patch.object(tv, "request", return_value={"id":"wrong"}):
            with self.assertRaises(ValueError): tv.app()

if __name__ == "__main__": unittest.main()
