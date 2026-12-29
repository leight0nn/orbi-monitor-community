# Getting help with Orbi Monitor

Orbi Monitor is an independent Wi-Fi diagnostic tool, not vendor support. macOS, Linux and Windows are intended targets, not verified compatibility claims. A result applies to the setup tested.

## Narrow down the symptom

1. Check the Python version (`python3 --version` or `py -3 --version` on Windows; use 3.9+). If the dashboard does not load, check that the server is running and use its localhost URL on the same computer.
2. Identify whether Orbi is acting as a router or access point (AP). In AP mode the default gateway may be a separate device. Note whether an upstream gateway probe is configured; an omitted probe is not packet loss.
3. From the same computer, compare the affected probe with system `ping` to the same authorized target. Use `ping -c 3 TARGET` on macOS/Linux or `ping -n 3 TARGET` on Windows, replacing `TARGET` locally. Distinguish a missing command or permission error from a timeout. Some devices ignore ping even when working.
4. If numeric targets reply but name lookups fail, check DNS separately, for example with `nslookup example.com` if installed. Record whether it resolved, not the raw output. Repeat once, changing only one condition such as Wi-Fi versus Ethernet if available.

## Share the smallest useful example

If issues are available, search first. Use **Bug report** for unexpected behavior, **Compatibility observation** for a particular setup (including partial results), or **Feature request** for a new use case. Include the revision, environment, steps, expected and actual results, and frequency. Unknown details are fine. For vulnerabilities, follow [Security](SECURITY.md) instead.

A short summary is usually enough: “Router mode, Wi-Fi, upstream not configured; Orbi replied in all three attempts, DNS timed out twice.” If needed, manually inspect a short excerpt of the redacted text report. Replace IP and MAC addresses, SSIDs, hostnames, serial numbers, usernames, paths and precise timestamps with consistent aliases such as `ORBI` and `GATEWAY`. Never upload credentials, configuration, SQLite files, raw logs or unreviewed screenshots.
