# Plex Kiosk 1.0.0

A lightweight Samsung Tizen watchdog that keeps the installed Plex app in the foreground via the TV's local HTTP API. No firmware modifications, media processing, incoming ports, GPU or persistent storage. Python standard library only.

## TrueNAS 25.10 Goldeye

1. Copy [truenas.yaml](truenas.yaml).
2. Set the required `TV_IP` environment variable in the YAML to your television's LAN IPv4 address. Reserve this address in your router. No private address is embedded in the image or public template.
3. Set `KIOSK_MODE: observe` for initial testing.
4. In Apps > Discover Apps > menu > Install via YAML, name the app plex-kiosk and paste your edited YAML. The registry image must first be published; if private, configure registry read credentials.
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

## Compatibility and limitations

The API was manually verified on Samsung UN75TU690TFXZA, firmware T-KTSU2SAKUC 1101.6, platform 20_KANTSU2_UHD_BASIC2, Plex 5.64.1. The complete watchdog still needs live TV acceptance testing. This is not OS-level kiosk mode; users can briefly leave Plex. Check whether the TV remains off in standby and whether volume and normal menus interrupt playback. Resource limits in the YAML are initial ceilings, not measurements. 
