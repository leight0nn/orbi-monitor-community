import subprocess
import threading
import unittest
from unittest.mock import patch

import probes


class ProbeTests(unittest.TestCase):
    def test_router_only_private_default(self):
        for system, text, expected in [
            ("Darwin", "  gateway: 10.0.0.1\n  interface: en1", "10.0.0.1"),
            ("Linux", "default via 172.16.1.1 dev wlan0", "172.16.1.1"),
            (
                "Windows",
                ("0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.2 50\n"
                "0.0.0.0 0.0.0.0 10.0.0.1 10.0.0.3 10"),
                "10.0.0.1",
            ),
            ("Linux", "default via 8.8.8.8 dev eth0", None),
            ("Darwin", "gateway: 127.0.0.1", None),
            ("Windows", "0.0.0.0 0.0.0.0 On-link 10.0.0.3 10", None),
        ]:
            with (
                self.subTest(text=text),
                patch("platform.system", return_value=system),
                patch(
                    "subprocess.run",
                    return_value=subprocess.CompletedProcess([], 0, text),
                ),
            ):
                self.assertEqual(probes.suggest_router(), expected)

    def test_unix_counts_and_native_latency(self):
        for system, output in [
            (
                "Darwin",
                ("5 packets transmitted, 4 packets received, 20.0% packet loss\n"
                "round-trip min/avg/max/stddev = 1.0/2.0/3.0/0.7 ms"),
            ),
            (
                "Linux",
                ("5 packets transmitted, 4 received, +1 errors, 20% packet loss\n"
                "rtt min/avg/max/mdev = 1/2/3/0.7 ms"),
            ),
        ]:
            with (
                patch("platform.system", return_value=system),
                patch(
                    "subprocess.run",
                    return_value=subprocess.CompletedProcess([], 0, output),
                ) as call,
            ):
                self.assertEqual(
                    probes._ping("10.0.0.1"),
                    {
                        "ip": "10.0.0.1",
                        "sent": 5,
                        "recv": 4,
                        "loss_pct": 20,
                        "avg": 2,
                        "max": 3,
                        "stddev": 0.7,
                    },
                )
                self.assertIn("5", call.call_args.args[0])
                self.assertLessEqual(call.call_args.kwargs["timeout"], 12)

    def test_loss_requires_a_measurement(self):
        with (
            patch("platform.system", return_value="Linux"),
            patch("subprocess.run") as call,
        ):
            call.return_value = subprocess.CompletedProcess(
                [], 1, "5 packets transmitted, 0 received"
            )
            self.assertEqual(probes._ping("10.0.0.1")["loss_pct"], 100)
            call.return_value = subprocess.CompletedProcess([], 2, "permission denied")
            self.assertIsNone(probes._ping("10.0.0.1")["loss_pct"])
            for error in [FileNotFoundError(), subprocess.TimeoutExpired("ping", 10)]:
                call.side_effect = error
                self.assertIsNone(probes._ping("10.0.0.1")["sent"])

    def test_windows_unreachable_is_not_a_reply(self):
        error = "Reply from 10.0.0.2: Destination host unreachable.\n"
        summary = "Packets: Sent = 5, Received = 5, Lost = 0 (0% loss)"
        with (
            patch("platform.system", return_value="Windows"),
            patch("subprocess.run") as call,
        ):
            call.return_value = subprocess.CompletedProcess([], 0, error * 5 + summary)
            self.assertEqual(probes._ping("10.0.0.1")["loss_pct"], 100)
            call.return_value.stdout = (
                error * 3 + "Reply from 10.0.0.1: bytes=32 time=2ms TTL=64\n"
                "Reply from 10.0.0.1: bytes=32 time=4ms TTL=64\n" + summary
            )
            self.assertEqual(
                probes._ping("10.0.0.1"),
                {
                    "ip": "10.0.0.1",
                    "sent": 5,
                    "recv": 2,
                    "loss_pct": 60,
                    "avg": 3,
                    "max": 4,
                    "stddev": 1,
                },
            )
            self.assertIn("-w", call.call_args.args[0])

    def test_dns_result_and_deadline(self):
        with patch("subprocess.run") as call:
            for code, expected in [(0, True), (10, False), (1, None)]:
                call.return_value = subprocess.CompletedProcess([], code)
                self.assertIs(probes._dns(), expected)
            self.assertIn("example.com", call.call_args.args[0][-1])
            self.assertLessEqual(call.call_args.kwargs["timeout"], 5)
            call.side_effect = subprocess.TimeoutExpired("dns", 4)
            self.assertIs(probes._dns(), False)
            call.side_effect = OSError()
            self.assertIsNone(probes._dns())

    def test_mac_wifi_only_when_active_default_is_wifi(self):
        with (
            patch("platform.system", return_value="Darwin"),
            patch("subprocess.run") as call,
        ):
            for interface, status, up in [
                ("en1", "active", True),
                ("en0", "active", None),
                ("en1", "inactive", None),
            ]:
                call.side_effect = [
                    subprocess.CompletedProcess([], 0, text)
                    for text in [
                        "interface: " + interface,
                        "Hardware Port: Wi-Fi\nDevice: en1",
                        "status: " + status,
                    ]
                ]
                self.assertEqual(probes._wifi(), {"up": up, "rssi": None})

    def test_parallel_targets_no_implicit_gateway(self):
        for mode, bgw in [("ap", ""), ("router", "192.168.1.254")]:
            config = {"mode": mode, "orbi": "10.0.0.1", "bgw": bgw, "wan": "1.1.1.1"}
            barrier = threading.Barrier(3 if bgw else 2, timeout=2)

            def ping(args, barrier=barrier, **kwargs):
                barrier.wait()
                return subprocess.CompletedProcess(
                    [], 0, "5 packets transmitted, 5 received"
                )

            with (
                patch("platform.system", return_value="Linux"),
                patch("probes._dns", return_value=True),
                patch("subprocess.run", side_effect=ping) as call,
            ):
                sample = probes.measure(config)
                self.assertEqual(call.call_count, barrier.parties)
                self.assertIs(sample["dns"], True)
                self.assertEqual(sample["wifi"], {"up": None, "rssi": None})
                for name in ("orbi", "bgw", "wan"):
                    hop = sample["hops"][name]
                    self.assertEqual(hop["ip"], config[name] or None)
                    self.assertEqual(hop["recv"], 5 if config[name] else None)

    def test_windows_incomplete_or_local_failure_not_loss(self):
        for output in [
            "Packets: Sent = 5, Received = 5",
            "PING: transmit failed. Error code 123.\nPackets: Sent = 5, Received = 0",
        ]:
            with (
                patch("platform.system", return_value="Windows"),
                patch(
                    "subprocess.run",
                    return_value=subprocess.CompletedProcess([], 1, output),
                ),
            ):
                self.assertIsNone(probes._ping("10.0.0.1")["loss_pct"])

    def test_no_fallback_to_secondary_linux_route(self):
        text = "default dev tun0 metric 10\ndefault via 10.0.0.1 dev eth0 metric 20"
        with (
            patch("platform.system", return_value="Linux"),
            patch(
                "subprocess.run", return_value=subprocess.CompletedProcess([], 0, text)
            ),
        ):
            self.assertIsNone(probes.suggest_router())
