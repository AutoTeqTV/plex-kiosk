# Plex Kiosk 1.0.0

A lightweight Samsung Tizen watchdog that keeps the installed Plex app in the foreground via the TV's local HTTP API. No firmware modifications, media processing, incoming ports, GPU or persistent storage. Python standard library only.

## TrueNAS 25.10 Goldeye

1. Copy [truenas.yaml](truenas.yaml).
2. Set the required `TV_IP` environment variable in the YAML to your television's LAN IPv4 address. Reserve this address in your router. No private address is embedded in the image or public template.
3. Set `KIOSK_MODE: observe` for initial testing.
4. In Apps > Discover Apps > menu > Install via YAML, name the app plex-kiosk and paste your edited YAML. The v1.0.0 registry image has been published and successfully pulled by TrueNAS.
5. After verifying the logs, change the mode to enforce. Stop the app to disable the kiosk.

The NAS must reach the TV on TCP 8001. Stop any other watchdog controlling the same TV.

## Environment variables

| Name | Default | Purpose |
|---|---|---|
| TV_IP | Required | TV LAN IPv4 address |
| KIOSK_MODE | enforce | enforce or observe |
| POLL_INTERVAL | 2 | Seconds between checks |
| MISSES_REQUIRED | 2 | Consecutive hidden-app readings |
| LAUNCH_COOLDOWN | 12 | Minimum seconds between launch attempts |
| HTTP_TIMEOUT | 3 | HTTP socket timeout |

Only sends launch commands when the TV reports on and Plex is confirmed hidden. Unknown states reset the miss count. No power commands or Wake-on-LAN.

## Build and tests

Run `python3 -m unittest discover -s tests -v` to run the unit tests. Build with `docker build -t plex-kiosk:1.0.0 .` and use that image in the deployment YAML for a local Docker installation.

## Verified compatibility

Version 1.0.0 passed all 10 user-reported live acceptance tests on the following configuration (December 11, 2026):

| Component | Tested configuration |
|---|---|
| TV model | Samsung UN75TU690TFXZA |
| Platform | 20_KANTSU2_UHD_BASIC2 |
| Firmware | T-KTSU2SAKUC-1101.6 |
| Plex TV app | 5.64.1 |
| Host | TrueNAS SCALE 25.10.8 Goldeye |
| Container | ghcr.io/autoteqtv/plex-kiosk:v1.0.0 |

### Live acceptance results

- [x] Plex launches when the TV powers on.
- [x] Plex returns after pressing Home.
- [x] Plex takes over after another app is opened.
- [x] Plex reopens after exiting with Back.
- [x] TV remains off for at least two minutes.
- [x] Plex launches again when the TV is powered back on.
- [x] Movie playback remains uninterrupted during testing.
- [x] Volume controls remain functional.
- [x] Stopping the TrueNAS app restores normal TV operation.
- [x] Restarting the TrueNAS app resumes enforcement.

### Observed resource usage

Two `docker stats --no-stream` samples on the tested host:

| Metric | Observed |
|---|---|
| CPU | 0.00% in both samples (rounded by Docker) |
| Memory | 23.75 MiB |
| Memory limit | 64 MiB |
| CPU limit | 0.1 core |
| PIDs | 1 |
| Cumulative block I/O | 6.32 MB read / 0 B written |
| Cumulative network I/O | 280–292 kB received / 133–138 kB sent |

These are short observations, not sustained or peak benchmarks. Keep the default resource limits for headroom. Docker log storage and image layers are not included in container block-write statistics.

## Limitations

This is watchdog-based kiosk behavior, not OS-level lockdown: users can briefly leave Plex before the next relaunch. Long-duration standby, NAS reboot recovery, network interruption recovery on real hardware, and compatibility with other Samsung models remain to be verified. Stop the app in TrueNAS to disable enforcement. If a TV reports itself as on while actually in standby, observe mode is useful for diagnosis.

