"""Orbi Monitor community edition: local web UI and sampler."""

import argparse
import ipaddress
import json
import sqlite3
import threading
import time
import webbrowser
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRIVATE = tuple(
    map(ipaddress.ip_network, ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])
)


def validate(c):
    if not isinstance(c, dict) or set(c) != {"orbi", "bgw", "wan", "mode", "interval"}:
        raise ValueError("Check all setup fields.")
    if (
        c["interval"] not in (30, 60, 300)
        or type(c["interval"]) is not int
        or c["mode"] not in ("ap", "router")
    ):
        raise ValueError("Invalid interval or mode.")
    if c["mode"] == "ap" and not c["bgw"]:
        raise ValueError("In AP mode enter the gateway that routes your traffic.")
    for key in ("orbi", "bgw", "wan"):
        if key == "bgw" and c[key] == "":
            continue
        try:
            ip = ipaddress.IPv4Address(str(c[key]))
        except ValueError:
            raise ValueError("Enter IPv4 addresses, not hostnames or URLs.") from None
        if str(ip) != c[key] or not (
            ip.is_global and not ip.is_multicast
            if key == "wan"
            else any(ip in n for n in PRIVATE)
        ):
            raise ValueError(
                "Use private IPv4 for local equipment and a public unicast IP for Internet."
            )
    if c["orbi"] == c["bgw"]:
        raise ValueError("Use separate Orbi and gateway addresses.")
    return json.dumps(c, sort_keys=True)


class Monitor:
    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()
        self.wake = threading.Event()
        self.busy = False
        self.failure = False
        self.next = 0.0
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, profile TEXT);
              CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY, profile TEXT, ts TEXT, body TEXT);
              CREATE INDEX IF NOT EXISTS recent ON samples(profile,id);
            """)
            row = db.execute("SELECT profile FROM settings WHERE id=1").fetchone()
            self.config = json.loads(row[0]) if row else None
            if self.config:
                validate(self.config)

    def configure(self, c):
        key = validate(c)
        with self.lock:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("INSERT OR REPLACE INTO settings VALUES (1,?)", (key,))
            self.config = dict(c)
            self.next = 0
            self.failure = False
            self.wake.set()

    def save(self, c, sample):
        ts = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO samples(profile,ts,body) VALUES (?,?,?)",
                (validate(c), ts, json.dumps(dict(sample, ts=ts), allow_nan=False)),
            )
            db.execute(
                "DELETE FROM samples WHERE ts < strftime('%Y-%m-%dT%H:%M:%S','now','-30 days')"
            )

    def snapshot(self):
        with self.lock:
            c = self.config
            state = {
                "config": c,
                "busy": self.busy,
                "failure": self.failure,
                "history": [],
                "events": [],
            }
        if not c:
            return state
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                "SELECT body FROM samples WHERE profile=? ORDER BY id DESC LIMIT 2016",
                (validate(c),),
            )
            history = [json.loads(row[0]) for row in rows][::-1]
        previous = None
        for s in history:
            d = s["diagnosis"]
            status = d["status"]
            if status != previous and (status != "ok" or previous is not None):
                state["events"].append(
                    {
                        "ts": s["ts"],
                        "status": status,
                        "title": "Recovered" if status == "ok" else d["title"],
                    }
                )
            previous = status
        state["history"] = history
        state["events"].reverse()
        return state

    def request(self):
        with self.lock:
            if (
                not self.config
                or self.busy
                or self.next - time.monotonic() > self.config["interval"] - 15
            ):
                raise ValueError("Wait at least 15 seconds between checks.")
            self.next = 0
            self.wake.set()

    def collect(self):
        from diagnosis import diagnose
        from probes import measure

        while True:
            with self.lock:
                self.wake.clear()
                c = self.config
                delay = max(0, self.next - time.monotonic()) if c else None
                if delay == 0:
                    self.busy = True
                    self.next = time.monotonic() + c["interval"]
            if delay != 0:
                self.wake.wait(delay)
                continue
            try:
                sample = measure(c)
                sample["diagnosis"] = diagnose(sample, c)
                self.save(c, sample)
                failed = False
            except Exception as exc:  # noqa: BLE001 - keep sampler alive; show failed checks in UI
                print("Check failed:", type(exc).__name__, flush=True)
                failed = True
            with self.lock:
                if c == self.config:
                    self.failure = failed
                self.busy = False


def server(m, port):
    class Handler(BaseHTTPRequestHandler):
        timeout = 8

        def log_message(self, *args):
            pass

        def trusted(self, write=False):
            host = "127.0.0.1:" + str(self.server.server_port)
            return self.headers.get("Host") == host and (
                not write or self.headers.get("Origin") == "http://" + host
            )

        def send(self, data, code=200, mime="application/json"):
            body = (json.dumps(data) if mime == "application/json" else data).encode()
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self.trusted():
                return self.send({}, 403)
            if self.path == "/":
                return self.send(
                    (ROOT / "community.html").read_text(encoding="utf-8"),
                    mime="text/html",
                )
            if self.path == "/state":
                return self.send(m.snapshot())
            if self.path == "/suggest":
                from probes import suggest_router

                return self.send({"ip": suggest_router()})
            if self.path == "/report":
                from diagnosis import support_report

                s = m.snapshot()
                if not s["history"]:
                    return self.send("No checks yet.", 409)
                return self.send(
                    support_report(s["history"], s["config"]), mime="text/plain"
                )
            self.send({}, 404)

        def do_POST(self):
            if not self.trusted(True):
                return self.send({}, 403)
            if self.headers.get("Content-Type") != "application/json":
                return self.send({}, 415)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024:
                    return self.send({}, 413)
                data = json.loads(self.rfile.read(size))
                if self.path == "/setup":
                    m.configure(data)
                elif self.path == "/check":
                    m.request()
                else:
                    return self.send({}, 404)
            except (ValueError, RecursionError) as e:
                return self.send(str(e), 400)
            except sqlite3.Error:
                return self.send("Cannot save local settings.", 500)
            self.send({"ok": True})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=Path.home() / ".orbi-monitor")
    args = parser.parse_args()
    args.data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    m = Monitor(args.data_dir / "community.sqlite3")
    with server(m, args.port) as http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print("Orbi Monitor ·", url, "· Ctrl+C to stop", flush=True)
        threading.Thread(target=m.collect, daemon=True).start()
        if not args.no_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
