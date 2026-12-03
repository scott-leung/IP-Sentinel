#!/usr/bin/env python3
"""Observe public region signals without modifying routing or sending synthetic activity."""

import argparse
import concurrent.futures
import ipaddress
import json
import os
import re
import subprocess

PROBES = {
    "cloudflare": "https://www.cloudflare.com/cdn-cgi/trace",
    "youtube": "https://www.youtube.com/",
    "youtube_premium": "https://www.youtube.com/premium",
    "gemini": "https://gemini.google.com/app",
}
MAX_BYTES = 3_000_000
MARKET = re.compile(r'"(?:GL|INNERTUBE_CONTEXT_GL)"\s*:\s*"([A-Z]{2})"')


def parse(name, status, body):
    row = {"http": status}
    if status != 200:
        return row
    if name == "cloudflare":
        values = dict(line.split("=", 1) for line in body.splitlines() if "=" in line)
        if re.fullmatch("[A-Z]{2}", values.get("loc", "")):
            row["region"] = values["loc"]
        try:
            row["exit"] = str(ipaddress.IPv4Address(values.get("ip", "")))
        except ValueError:
            pass
        if values.get("warp") in {"on", "off", "plus"}:
            row["warp"] = values["warp"]
    elif name.startswith("youtube"):
        codes = set(MARKET.findall(body))
        if len(codes) == 1:
            row["region"] = codes.pop()
    elif name == "gemini":
        row["page"] = bool(re.search(r"<title[^>]*>[^<]*Google Gemini[^<]*</title>", body, re.I))
    return row


def fetch(item):
    name, url = item
    # No login, cookies, location overrides, redirects, or user-supplied destinations.
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
    try:
        r = subprocess.run(
            ["/usr/bin/curl", "-q", "-4", "--noproxy", "*", "--proto", "=https",
             "--connect-timeout", "5", "--max-time", "12", "--max-filesize", str(MAX_BYTES),
             "--silent", "--show-error", "--compressed", "--user-agent",
             "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
             "--write-out", "\n%{http_code}", url],
            env=env, capture_output=True, timeout=14, check=False,
        )
        body, _, code = r.stdout.rpartition(b"\n")
        status = int(code) if re.fullmatch(rb"[0-9]{3}", code) else 0
        if r.returncode or len(body) > MAX_BYTES:
            return name, {"http": status, "error": "request_failed", "curl": r.returncode}
        return name, parse(name, status, body.decode("utf-8", errors="replace"))
    except (OSError, subprocess.TimeoutExpired):
        return name, {"http": 0, "error": "request_failed"}


def assess(probes, expected):
    # Two matching explicit fields are required; a blocked page or redirect is unknown.
    one = probes.get("youtube", {}).get("region")
    two = probes.get("youtube_premium", {}).get("region")
    if not one or not two:
        return "unknown", None
    if one != two:
        return "conflicting", None
    return ("match" if one == expected else "mismatch"), one


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--expected", required=True)
    args = p.parse_args()
    expected = args.expected
    if not re.fullmatch("[A-Z]{2}", expected):
        p.error("--expected must be a two-letter uppercase country code")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        probes = dict(pool.map(fetch, PROBES.items()))
    status, region = assess(probes, expected)
    record = {"expected": expected, "youtube_status": status, "youtube_region": region, "probes": probes}
    print(json.dumps(record, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
