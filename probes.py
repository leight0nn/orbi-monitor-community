"""Bounded, credential-free host probes. Unknown measurements are None."""

import ipaddress
import os
import platform
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def _run(args, timeout=3):
    return subprocess.run(
        args,
        check=False,
        timeout=timeout,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        errors="replace",
        env=dict(os.environ, LC_ALL="C"),
    )


def _ipv4(value):
    if isinstance(value, str):
        try:
            return ipaddress.IPv4Address(value)
        except ValueError:
            pass
    return None


def suggest_router():
    """Read the OS route table only. Never substitute a guessed subnet."""
    system = platform.system()
    command = {
        "Darwin": ["/sbin/route", "-n", "get", "default"],
        "Windows": ["route", "print", "-4"],
        "Linux": ["ip", "-4", "route", "show", "default"],
    }.get(system)
    if not command:
        return None
    try:
        result = _run(command)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode:
        return None
    text = result.stdout
    if system == "Windows":
        rows = [line.split() for line in text.splitlines()]
        active = [
            r
            for r in rows
            if len(r) == 5 and r[:2] == ["0.0.0.0"] * 2 and r[4].isdigit()
        ]
        if not active:
            return None
        gateway = min(active, key=lambda r: int(r[4]))[2]
    else:
        pattern = (
            r"^\s*gateway:\s+(\S+)" if system == "Darwin" else r"\Adefault via (\S+)"
        )
        match = re.search(pattern, text, re.MULTILINE)
        gateway = match[1] if match else None
    address = _ipv4(gateway)
    if address and any(
        address in ipaddress.ip_network(net)
        for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ):
        return str(address)
    return None


def _ping(ip):
    hop = {
        "ip": ip or None,
        "sent": None,
        "recv": None,
        "loss_pct": None,
        "avg": None,
        "max": None,
        "stddev": None,
    }
    if not _ipv4(ip):
        return hop
    system = platform.system()
    args = ["ping", "-n", "-c", "5", "-W", "1", ip]
    if system == "Darwin":
        args = ["/sbin/ping", "-n", "-c", "5", "-W", "1000", "-t", "7", ip]
    elif system == "Windows":
        args = ["ping", "-4", "-n", "5", "-w", "1000", ip]
    try:
        text = _run(args, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return hop
    if system == "Windows":
        return _windows_ping(text, hop)
    counts = re.search(r"(\d+) packets transmitted, (\d+) (?:packets )?received", text)
    if not counts:
        return hop
    sent, recv = map(int, counts.groups())
    if not 0 <= recv <= sent or not sent:
        return hop
    hop.update(sent=sent, recv=recv, loss_pct=100 * (sent - recv) / sent)
    times = re.search(
        r"min/avg/max/(?:stddev|mdev) = [\d.]+/([\d.]+)/([\d.]+)/([\d.]+) ms", text
    )
    if recv and times:
        hop.update(zip(("avg", "max", "stddev"), map(float, times.groups())))
    return hop


def _windows_ping(text, hop):
    # Windows counts ICMP errors as received. Only echo replies carry TTL.
    summary = re.search(r"Sent = (\d+), Received = (\d+)", text)
    if not summary or re.search(
        r"general failure|transmit failed", text, re.IGNORECASE
    ):
        return hop
    sent, reported = map(int, summary.groups())
    replies = [
        line
        for line in text.splitlines()
        if re.search(r"\bTTL=\d+", line, re.IGNORECASE)
    ]
    recv = len(replies)
    errors = len(re.findall(r"unreachable|TTL expired", text, re.IGNORECASE))
    if not sent or not recv <= reported <= sent or reported > recv + errors:
        return hop
    hop.update(sent=sent, recv=recv, loss_pct=100 * (sent - recv) / sent)
    # '<1ms' has no exact numeric value.
    times = [
        int(t)
        for line in replies
        for t in re.findall(r"time=(\d+)ms", line, re.IGNORECASE)
    ]
    if recv and len(times) == recv:
        hop.update(
            avg=statistics.mean(times), max=max(times), stddev=statistics.pstdev(times)
        )
    return hop


def _dns():
    # The OS resolver has no portable deadline; isolate it in a killable child.
    query = """
import socket
try:
    socket.getaddrinfo('example.com', None)
except socket.gaierror:
    raise SystemExit(10)
"""
    try:
        result = _run([sys.executable, "-I", "-S", "-c", query], timeout=4)
    except subprocess.TimeoutExpired:
        return False
    except OSError:
        return None
    return {0: True, 10: False}.get(result.returncode)


def _wifi():
    unknown = {"up": None, "rssi": None}
    if platform.system() != "Darwin":
        return unknown
    try:
        route = _run(["/sbin/route", "-n", "get", "default"], timeout=2)
        interface = re.search(r"interface:\s+(en\d+)\b", route.stdout)
        if route.returncode or not interface:
            return unknown
        ports = _run(["/usr/sbin/networksetup", "-listallhardwareports"], timeout=2)
        devices = re.findall(r"Hardware Port: Wi-Fi\s+Device: (en\d+)", ports.stdout)
        if ports.returncode or interface[1] not in devices:
            return unknown
        link = _run(["/sbin/ifconfig", interface[1]], timeout=2)
        if not link.returncode and re.search(
            r"^\s*status: active\s*$", link.stdout, re.MULTILINE
        ):
            return {"up": True, "rssi": None}
    except (OSError, subprocess.TimeoutExpired):
        pass
    return unknown


def measure(config):
    """Probe explicit destinations only; AP mode changes interpretation, not targets."""
    targets = {name: config.get(name) for name in ("orbi", "bgw", "wan")}
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = {ip: pool.submit(_ping, ip) for ip in set(targets.values())}
        dns = pool.submit(_dns)
        wifi = pool.submit(_wifi)
        hops = {name: jobs[ip].result().copy() for name, ip in targets.items()}
        return {"hops": hops, "dns": dns.result(), "wifi": wifi.result()}
