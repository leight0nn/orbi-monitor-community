"""Interpret one probe at a time; summarize history without exporting raw fields."""

_COMPARE = (
    "Repeat on Ethernet with Wi-Fi off, then on Wi-Fi with Ethernet unplugged. "
    "If only Wi-Fi struggles, retest beside the main Orbi."
)


def _result(status, title, *steps):
    return {"status": status, "title": title, "advice": [*steps, _COMPARE]}


def diagnose(sample, config):
    hops = sample.get("hops") or {}
    wan = hops.get("wan") or {}
    dns = sample.get("dns")
    orbi = hops.get("orbi") or {}
    bgw = (hops.get("bgw") or {}) if config.get("bgw") else {}
    gateway = bgw if config.get("mode") == "ap" else orbi
    wifi = sample.get("wifi") or {}

    if wan.get("sent") and wan.get("recv") == 0:
        if dns is False:
            if wifi.get("up") is False:
                return _result(
                    "problem",
                    "Wi-Fi reports down; WAN ping and DNS failed",
                    "Check the active interface; reconnect if using Wi-Fi.",
                )
            step = (
                "Check the gateway uplink and service status on another device."
                if gateway.get("recv")
                else "Check the local connection, gateway address and cables first."
            )
            return _result(
                "problem",
                "WAN ping and DNS lookup both failed",
                step,
                "Try several sites; one ICMP target cannot confirm an outage.",
            )
        return _result(
            "warning",
            "No WAN ping replies",
            "Open a site and try another target; ICMP may be filtered.",
        )
    if dns is False:
        return _result(
            "problem",
            "DNS lookup failed",
            "Try several domain names and compare with another resolver.",
        )
    if not wan.get("sent") or wan.get("recv") is None:
        return _result(
            "unknown",
            "WAN probe unavailable",
            "Check the WAN target and ping permissions, then rerun the probe.",
        )
    role = "Orbi access point" if config.get("mode") == "ap" else "Orbi router"
    for label, probe in (("WAN", wan), (role, orbi), ("Upstream gateway", bgw)):
        if not probe.get("sent") or probe.get("recv") is None:
            continue
        if probe["recv"] == 0:
            return _result(
                "warning",
                label + " silent but WAN replies received",
                "Verify the local address and ICMP settings; blocked pings "
                "do not prove forwarding failed.",
            )
        if probe["recv"] < probe["sent"]:
            return _result(
                "warning",
                label + " ping loss",
                "Repeat against a second target; ICMP can be rate-limited.",
            )
        # Screening thresholds in ms, not a service guarantee.
        avg, peak, spread = (150, 400, 50) if label == "WAN" else (30, 100, 20)
        if any(
            (probe.get(key) or 0) >= limit
            for key, limit in (("avg", avg), ("max", peak), ("stddev", spread))
        ):
            return _result(
                "warning",
                label + " latency is high or variable",
                "Pause large transfers and compare repeated pings at idle.",
            )
    if wifi.get("up") is True and (wifi.get("rssi") or 0) <= -70:
        return _result(
            "warning",
            "Weak Wi-Fi signal",
            "Move closer to the access point and compare signal strength.",
        )
    return _result(
        "ok",
        "No issues detected in the available checks",
        "Repeat during the slowdown and compare with this baseline.",
    )


def _hop_summary(samples, key):
    sent = received = timed = 0
    elapsed = 0.0
    for sample in samples:
        hop = (sample.get("hops") or {}).get(key) or {}
        n, replies, avg = hop.get("sent"), hop.get("recv"), hop.get("avg")
        if type(n) is not int or type(replies) is not int or not 0 <= replies <= n:
            continue
        sent += n
        received += replies
        if replies and type(avg) in (int, float) and 0 <= avg < float("inf"):
            timed += replies
            elapsed += replies * avg
    if not sent:
        return "unavailable"
    lost = sent - received
    mean = f"{elapsed / timed:.1f} ms" if timed else "unavailable"
    return f"{lost}/{sent} lost ({lost / sent:.1%}), mean RTT {mean}"


def support_report(samples, config):
    samples = list(samples)
    lines = ["Orbi Monitor support summary", f"Samples: {len(samples)}"]
    for key, label in (("orbi", "Orbi"), ("bgw", "BGW"), ("wan", "WAN")):
        if key != "bgw" or config.get("bgw"):
            lines.append(f"{label}: {_hop_summary(samples, key)}")
    failed = sum(row.get("dns") is False for row in samples)
    checked = failed + sum(row.get("dns") is True for row in samples)
    rate = f"{failed}/{checked} ({failed / checked:.1%})" if checked else "unavailable"
    lines.append("DNS failures: " + rate)
    mode = {"ap": "Access point", "router": "Router"}.get(config.get("mode"), "Unknown")
    lines.insert(1, "Mode: " + mode)
    counts = {"ok": 0, "warning": 0, "problem": 0, "unknown": 0}
    down = known = 0
    for row in samples:
        status = (row.get("diagnosis") or {}).get("status")
        counts[status if status in counts else "unknown"] += 1
        up = (row.get("wifi") or {}).get("up")
        known += type(up) is bool
        down += up is False
    lines.append(
        "Wi-Fi reported down: "
        + (f"{down}/{known} ({down / known:.1%})" if known else "unavailable")
    )
    lines.append("Diagnoses: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))
    lines.append("ICMP loss alone does not establish an outage.")
    return "\n".join(lines)
