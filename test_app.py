import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import app

CONFIG = {
    "mode": "router",
    "orbi": "192.168.1.1",
    "bgw": "",
    "wan": "1.1.1.1",
    "interval": 60,
}


class LocalTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.m = app.Monitor(self.path)

    def test_config(self):
        for changes in [
            {"orbi": "127.0.0.1"},
            {"orbi": "8.8.8.8"},
            {"bgw": CONFIG["orbi"]},
            {"wan": "-x"},
            {"interval": 0},
            {"mode": "other"},
            {"mode": "ap"},
        ]:
            with self.assertRaises(ValueError):
                self.m.configure(dict(CONFIG, **changes))
        self.m.configure(CONFIG)
        self.assertEqual(app.Monitor(self.path).config, CONFIG)

    def test_history(self):
        self.m.configure(CONFIG)
        for status in ["warning", "warning", "ok"]:
            self.m.save(CONFIG, {"diagnosis": {"status": status, "title": status}})
        state = self.m.snapshot()
        self.assertEqual(len(state["history"]), 3)
        self.assertEqual(
            [x["title"] for x in state["events"]], ["Recovered", "warning"]
        )
        self.m.configure(dict(CONFIG, wan="9.9.9.9"))
        self.assertFalse(self.m.snapshot()["history"])
        self.m.configure(CONFIG)
        self.assertEqual(len(self.m.snapshot()["history"]), 3)

    def test_server(self):
        server = app.server(self.m, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:" + str(server.server_port)

        def send(path, **headers):
            req = urllib.request.Request(
                base + path,
                json.dumps(CONFIG).encode(),
                {"Content-Type": "application/json", **headers},
            )
            return urllib.request.urlopen(req, timeout=3).read()

        for headers in [
            {},
            {"Origin": "https://other.test"},
            {"Host": "other.test", "Origin": base},
        ]:
            with self.assertRaises(urllib.error.HTTPError) as err:
                send("/setup", **headers)
            self.assertEqual(err.exception.code, 403)
        send("/setup", Origin=base)
        self.assertEqual(self.m.config, CONFIG)
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/local.json")
