# IP-Sentinel: read-only geography monitor

This branch replaces the agent in [hotyue/IP-Sentinel](https://github.com/hotyue/IP-Sentinel) at [fb0f833](https://github.com/hotyue/IP-Sentinel/commit/fb0f833bbb84eeaa72dc8058c3bc679cde1e86d6). It keeps the idea of comparing independent region signals. It removes the installer, remote control, telemetry, artificial browsing, reputation scoring, third-party scripts, and update jobs. No code is fetched at runtime. See [LICENSE](LICENSE) for AGPL-3.0.

Four fixed HTTPS requests go out directly over IPv4, without credentials, cookies, redirects or an HTTP proxy. Cloudflare reports its own location estimate; YouTube home and Premium need to agree before the script reports a YouTube region. A Gemini page check is only an unauthenticated availability signal. An ambiguous or unavailable probe is reported separately. These signals do not establish Google Search geolocation, logged-in feature availability, or IP reputation.

Requires Python 3, curl and systemd for scheduling. Review a specific commit before installation. Install `geo_monitor.py` at `/opt/ip-sentinel-geo/geo_monitor.py` and the two unit files under `/etc/systemd/system/`, both owned by root. The service itself runs as a transient unprivileged user. For a US egress, run `systemctl daemon-reload`, then `systemctl start ip-sentinel-geo@US.service` and `systemctl enable --now ip-sentinel-geo@US.timer`. Inspect with `journalctl -u ip-sentinel-geo@US.service -o cat`. Replace `US` with the expected region. To stop scheduling, run `systemctl disable --now ip-sentinel-geo@US.timer`.

This software does not change routes or edit vendor IP databases. If a Google region error persists, use [Google's IP correction form](https://support.google.com/websearch/workflow/9308722).
