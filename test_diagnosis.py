import unittest

import diagnosis

CONFIG = {
    "orbi": "192.168.0.1",
    "bgw": "192.168.1.254",
    "wan": "203.0.113.2",
    "mode": "router",
}


def hop(sent=4, recv=4, avg=5):
    return {
        "sent": sent,
        "recv": recv,
        "avg": avg if recv else None,
        "loss_pct": 100 * (sent - recv) / sent,
        "max": None,
        "stddev": None,
    }


def sample(**changes):
    hops = {key: dict(hop(), ip=CONFIG[key]) for key in ("orbi", "bgw", "wan")}
    hops.update(changes)
    return {"hops": hops, "dns": True, "wifi": {"up": True, "rssi": None}}


class DiagnosisTests(unittest.TestCase):
    def check_result(self, data, status, **config):
        result = diagnosis.diagnose(data, dict(CONFIG, **config))
        self.assertEqual(result["status"], status, result)
        self.assertTrue(result["title"])
        self.assertIn(len(result["advice"]), (2, 3))
        text = " ".join(result["advice"])
        self.assertIn("Ethernet", text)
        self.assertIn("Wi-Fi", text)
        return result["title"] + " " + text

    def test_optional_gateway_and_missing_signal(self):
        self.check_result(sample(bgw=hop(recv=0)), "ok", bgw="")

    def test_incomplete_checks_are_not_loss(self):
        data = sample(orbi=None, bgw=None, wan={"sent": None, "recv": None})
        data.update(dns=None, wifi=None)
        self.check_result(data, "unknown")
        self.check_result(sample(wan=None), "unknown")

    def test_dns_failure_with_replies(self):
        self.assertIn("DNS", self.check_result(dict(sample(), dns=False), "problem"))

    def test_wan_silence_needs_corroboration(self):
        data = sample(wan=hop(recv=0))
        self.assertIn("ICMP", self.check_result(data, "warning"))
        self.check_result(dict(data, dns=None), "warning")
        self.assertIn("DNS", self.check_result(dict(data, dns=False), "problem"))
        data["hops"].update(orbi=hop(recv=0), bgw=hop(recv=0))
        self.assertIn("local", self.check_result(dict(data, dns=False), "problem"))

    def test_gateway_silence_is_not_an_outage(self):
        for key in ("orbi", "bgw"):
            text = self.check_result(sample(**{key: hop(recv=0)}), "warning")
            self.assertIn("ICMP", text)
        text = self.check_result(sample(orbi=hop(recv=0)), "warning", mode="ap")
        self.assertIn("access point", text)
        self.assertNotIn("Orbi router", text)

    def test_performance_warnings(self):
        for key in ("wan", "orbi", "bgw"):
            for probe in (
                hop(recv=3),
                hop(avg=210),
                dict(hop(), stddev=80),
                dict(hop(), max=600),
            ):
                with self.subTest(key=key, probe=probe):
                    self.check_result(sample(**{key: probe}), "warning")
        self.check_result(sample(orbi=hop(avg=40), wan=hop(avg=40)), "warning")
        self.check_result(sample(wan=hop(avg=40)), "ok")

    def test_wifi_state_is_not_route_evidence(self):
        self.check_result(dict(sample(), wifi={"up": False}), "ok")
        self.check_result(dict(sample(), wifi={"up": True, "rssi": -79}), "warning")
        data = dict(sample(wan=hop(recv=0)), wifi={"up": False}, dns=False)
        self.assertIn("reconnect", self.check_result(data, "problem"))


class ReportTests(unittest.TestCase):
    def test_weighted_metrics_skip_missing_checks(self):
        rows = [
            sample(wan=hop(2, 1, 10)),
            dict(sample(wan=hop(9, 9, 30)), dns=False),
            dict(sample(wan=None), dns=None),
        ]
        report = diagnosis.support_report(rows, CONFIG)
        self.assertIn("WAN: 1/11 lost (9.1%), mean RTT 28.0 ms", report)
        self.assertIn("DNS failures: 1/2 (50.0%)", report)
        self.assertIn("Samples: 0", diagnosis.support_report([], CONFIG))

    def test_only_fixed_labels_and_aggregates_are_exported(self):
        secret = "Alice-Private"
        row = dict(
            sample(wan=hop(recv=0)),
            ts="2026-01-01T01:02:03Z",
            diagnosis={"status": "warning", "title": secret, "advice": [secret]},
            wifi={"ssid": secret, "up": False, "rssi": None},
        )
        row["hops"]["orbi"]["avg"] = secret
        other = dict(row, diagnosis={"status": secret}, wifi=None)
        report = diagnosis.support_report(
            [row, other], dict(CONFIG, mode=secret, bgw="")
        )
        for token in (secret, row["ts"], "BGW", *CONFIG.values()):
            self.assertNotIn(token, report)
        self.assertIn("warning: 1", report)
        self.assertIn("unknown: 1", report)
        self.assertIn("Wi-Fi reported down: 1/1", report)
        self.assertIn("WAN: 8/8 lost (100.0%), mean RTT unavailable", report)
        self.assertIn(
            "Access point", diagnosis.support_report([row], dict(CONFIG, mode="ap"))
        )
