# Orbi Monitor Community

## TL;DR

When a video call freezes, is it your Wi-Fi or your internet connection? **Orbi Monitor** runs on your computer and compares how reliably it can reach your Orbi, your gateway and the internet. A local dashboard shows delays and missed replies over time and suggests what to try next. No router password, cloud account or network changes needed.

[Download the beta](https://github.com/leight0nn/orbi-monitor-community/releases/tag/v0.1.0-beta) · [Setup](#start-here) · [Ask a question](https://github.com/leight0nn/orbi-monitor-community/discussions) · [Report a bug](https://github.com/leight0nn/orbi-monitor-community/issues/new/choose)

## Dashboard screenshots

**Network setup** — Choose how your Orbi connects to the internet and how often to check it. The addresses shown are examples. Use your own network’s addresses, and leave the gateway blank if you’re in router mode and don’t know it.

![Orbi Monitor setup in router mode with example Orbi and gateway addresses, an internet test destination, a one-minute interval and the Start monitoring button.](docs/dashboard-setup.png)

The next two screenshots show the same hour of simulated data. The latest check looks healthy, but the charts show why a video call might have frozen earlier.

**Overview · Light mode** — See the latest response times, missed replies and name lookup result, along with a suggested next step.

![Light dashboard showing a healthy latest check, three response-time cards, a successful DNS check and two earlier spikes in internet latency.](docs/dashboard-overview.png)

**Latency and packet loss · Dark mode** — Hover over a spike to compare all three destinations. Here, the internet response took 93.8 ms while the Orbi and gateway stayed responsive. Only the internet check missed replies. Try a second internet destination before assuming the ISP is at fault.

![Dark dashboard with a tooltip showing 3.8 ms to the Orbi, 12.1 ms to the gateway and 93.8 ms to the internet. Only the internet row shows packet loss.](docs/dashboard-charts.png)

## How it works

When you open a website, your computer sends a request over Wi-Fi or Ethernet to your Orbi. In a typical home setup, the Orbi passes it to the **gateway** (the box connecting your home to your provider). Your **internet service provider (ISP)** carries it toward the website. The response travels back to your computer.

Orbi Monitor sends its own small test messages, called **pings**. It doesn’t read your browsing traffic. The animation shows three separate checks, one at a time for clarity. In the app they run in parallel.

![Three round trips from the computer running Orbi Monitor: to the Orbi router, through the Orbi to the gateway, and through both devices and the ISP to a public internet destination.](docs/network-path.gif)

1. **Can I reach my Orbi?** This checks the connection inside your home. If you’re using a satellite, the connection between the satellite and the main Orbi is part of that path.
2. **Can I reach my gateway?** This checks a little farther, without needing a public website. Some gateways ignore pings even when they’re passing traffic normally.
3. **Can I reach the internet?** This checks the full path through your ISP to a public destination. The app separately checks whether your computer can look up a name like `example.com` using DNS.

The dashboard records **latency** (how long a reply takes) and **packet loss** (the share of pings that get no reply). It measures the experience of the computer running the app, not the speed of every device in your home.

**For example:** If calls freeze upstairs and even the Orbi check slows down, repeat the test beside the main Orbi. If the delay disappears, investigate Wi-Fi coverage or the satellite connection first. If the Orbi stays responsive but the internet check slows down, try a second destination before blaming your ISP.

*Independent community project. Not affiliated with NETGEAR.*

## Security: verify before you run

Review **any repository, including this one**, before running code or installing an AI skill. [Check the download and compare it with the source](SECURITY.md#verify-the-download) using tools already on your computer.

**Never upload passwords or credentials.** The app and skill do not need them. Keep router backups, screenshots, logs and your monitoring database out of GitHub and AI chats. Review even a redacted summary before sharing.

## Get help from Claude, ChatGPT or another assistant

[Download the Orbi troubleshooting skill](https://github.com/leight0nn/orbi-monitor-community/releases/download/v0.1.0-beta/orbi-troubleshoot.zip) · [Setup and plain-text option](AGENT-SKILLS.md)

Open **Get help → Copy report**, review the summary, then paste it into your assistant with a description of the problem. The skill explains what the numbers mean and suggests one comparison at a time. It does not connect to your network or send the report automatically.

## Start here

1. Connect the computer to your home network. Use a supported Python 3 release (3.11 or later recommended) and make sure the operating system’s `ping` command is available. On minimal Linux systems you may need `iputils-ping` and `iproute2`. Use a regular account, not administrator privileges.
2. Extract the community ZIP and open its folder. On Windows run `py -3 app.py`; on macOS or Linux run `python3 app.py`. The dashboard opens at http://127.0.0.1:8767/. No Python packages are required. If the port is busy, add `--port 8768`.
3. Choose a mode. Verify the suggested address; VPNs, multiple network adapters and guest networks can change which route is used. Only test systems you own or are authorized to check.

| How the network works | Orbi field | Gateway field |
|---|---|---|
| Orbi routes, including IP passthrough | Orbi LAN address | ISP box management address if reachable, otherwise blank |
| Orbi in access point mode | Orbi management address from the gateway’s client list | Main router / default gateway |

Use private IPv4 addresses for local devices. If a bridged modem cannot respond, leave the optional gateway blank. For the Internet check, use a public IPv4 address that answers ping. The default is Cloudflare’s 1.1.1.1. The app also asks your system resolver for example.com. Those requests are visible to their destinations. No usage analytics or automatic uploads.

4. Start monitoring. The first check takes several seconds. Keep the process running and computer awake. Closing the browser does **not** stop monitoring. Press Ctrl+C in the terminal to stop. Relaunch to resume with saved settings. Use `--no-browser` to suppress browser launch.

## Read the results

- **Orbi and Internet both lose replies:** repeat near the primary unit, then wired to the same unit with Wi-Fi off. If only the satellite location fails, check placement and backhaul. These are end-to-end observations, not radio measurements.
- **Orbi stays responsive but the Internet does not:** compare another public target and another device before contacting the ISP. A single destination can rate-limit ping. A management IP may ignore it altogether.
- **IP checks work but DNS fails:** try the same website on a second device and compare resolver settings. One cached lookup cannot prove every site resolves.
- **No measurements:** check `ping` permissions, network selection and target addresses. Unknown is not zero loss. Five pings per target give coarse samples, not continuous coverage. A successful check can miss brief interruptions. Router speeds and bandwidth are not inferred from latency.

The app stores settings and samples in `~/.orbi-monitor/community.sqlite3`. Use `--data-dir PATH` for a separate profile. Changing targets, mode or interval starts a separate view; restore the same settings to return. Old samples are pruned on collection after 30 days. Charts, events and the share report use at most the latest 2,016 checks for the selected settings. Events reflect transitions in this window, not system notifications. To erase the history, stop the app and delete its dedicated data folder. Never publish that folder.

## Get involved

Read [support](SUPPORT.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md) and the [code of conduct](CODE_OF_CONDUCT.md). Help validate another Orbi model, gateway, operating system or ping locale. Use **Get help** to review a summary before sharing. Do not attach your database or raw screenshots. The app is computer-local; don’t expose the server to a network.

**Beta status:** Tested on a live macOS network. Windows and Linux ping parsing has been tested with sample output, not live machines. Wi-Fi link detection is limited to macOS; unsupported readings display as unknown. Contributions and compatibility reports are welcome. Released under the [MIT License](LICENSE).

For offline tests from source: `python3 -m unittest discover`. Optional Chrome smoke test with Playwright: run the app with an empty temporary data directory and `--no-browser`, create a `data` folder for screenshots, then run `python3 browser_check.py http://127.0.0.1:8767/ ORBI_IP GATEWAY_IP` with your own addresses. This starts real probes.
