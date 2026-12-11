"""Samsung Plex kiosk watchdog using the local TV REST API."""
import ipaddress
import json
import logging
import math
import os
import signal
import threading
import time
import urllib.request
from dataclasses import dataclass

VERSION = "1.0.0"
PLEX_ID = "3201512006963"
LOG = logging.getLogger("plex-kiosk")


def number(name, default, minimum, maximum):
    value = float(os.environ.get(name, str(default)))
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


@dataclass(frozen=True)
class Config:
    ip: str
    interval: float = 2
    cooldown: float = 12
    timeout: float = 3
    misses: int = 2
    mode: str = "enforce"

    @classmethod
    def load(cls):
        ip = str(ipaddress.IPv4Address(os.environ["TV_IP"]))
        mode = os.environ.get("KIOSK_MODE", "enforce")
        if mode not in ("enforce", "observe"):
            raise ValueError("KIOSK_MODE must be enforce or observe")
        misses = number("MISSES_REQUIRED", 2, 1, 20)
        if not misses.is_integer():
            raise ValueError("MISSES_REQUIRED must be an integer")
        return cls(ip, number("POLL_INTERVAL", 2, 1, 300),
                   number("LAUNCH_COOLDOWN", 12, 3, 600),
                   number("HTTP_TIMEOUT", 3, 0.5, 30), int(misses), mode)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TV:
    def __init__(self, config):
        self.base = f"http://{config.ip}:8001/api/v2"
        self.timeout = config.timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, suffix, method="GET"):
        req = urllib.request.Request(self.base + suffix, method=method)
        with self.opener.open(req, timeout=self.timeout) as response:
            body = response.read(65537)
        if len(body) > 65536:
            raise ValueError("TV response exceeds limit")
        return json.loads(body)

    def power(self):
        data = self.request("/")
        return data["device"].get("PowerState")

    def app(self):
        data = self.request("/applications/" + PLEX_ID)
        if data.get("id") != PLEX_ID:
            raise ValueError("Unexpected application ID")
        return data

    def launch(self):
        return self.request("/applications/" + PLEX_ID, "POST")


class Watchdog:
    def __init__(self, tv, config, clock=time.monotonic):
        self.tv, self.config, self.clock = tv, config, clock
        self.missing = 0
        self.last_launch = float("-inf")
        self.state = None

    def report(self, state):
        if self.state != state:
            LOG.info("%s", state)
            self.state = state

    def tick(self):
        try:
            power = self.tv.power()
            if not isinstance(power, str) or power.lower() != "on":
                self.missing = 0
                self.report("TV not reporting power on")
                return
            app = self.tv.app()
            running, visible = app.get("running"), app.get("visible")
            if running is True and visible is True:
                self.missing = 0
                self.report("Plex active")
                return
            if visible is not False or not isinstance(running, bool):
                self.missing = 0
                self.report("Plex status uncertain")
                return
            self.missing = min(self.missing + 1, self.config.misses)
            self.report("Plex not visible")
            if self.config.mode == "observe" or self.missing < self.config.misses:
                return
            now = self.clock()
            if now - self.last_launch < self.config.cooldown:
                return
            # Recheck power immediately before any write request.
            power = self.tv.power()
            if not isinstance(power, str) or power.lower() != "on":
                self.missing = 0
                self.report("TV not reporting power on")
                return
            self.last_launch = now
            self.missing = 0
            result = self.tv.launch()
            if result is True:
                LOG.info("Plex launch accepted; verifying on subsequent polls")
            else:
                LOG.warning("TV did not confirm Plex launch")
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            self.missing = 0
            self.report(f"TV unavailable or invalid response ({type(exc).__name__})")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = Config.load()
    except (ValueError, KeyError) as exc:
        LOG.error("Invalid configuration: %s", exc)
        return 2
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    LOG.info("Plex Kiosk %s started; TV=%s mode=%s", VERSION, config.ip, config.mode)
    watchdog = Watchdog(TV(config), config)
    while not stop.is_set():
        watchdog.tick()
        stop.wait(config.interval)
    LOG.info("Plex Kiosk stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
