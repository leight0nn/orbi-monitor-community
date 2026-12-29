# Security and privacy

Orbi Monitor is an independent project. Its community design calls for a localhost-only dashboard and no router or Wi-Fi credentials. Do not expose the dashboard through a LAN listener, proxy, tunnel or port forward. Localhost does not isolate users on a shared computer. Protect local SQLite history, backups and configuration with account permissions.

Local storage does not mean offline operation: system ping sends traffic to its targets and DNS queries can reach a resolver. Use only networks and targets you have permission to test.

## Review any repository, including this one

Before installing, running commands or enabling an AI skill, check the owner, exact revision and files. Repeat after updates. If you cannot review the code yourself, ask someone you trust. Do not rely on popularity, a green build or an AI review alone.

- Start with the [beta source tree](https://github.com/leight0nn/orbi-monitor-community/tree/c194aa9b07e6d82e79b46beca4c0f91e99d79c43). Read `app.py` for server access and storage, `probes.py` for network requests and system commands, `diagnosis.py` for shared report fields and `community.html` for browser behavior. Inspect hidden files, dependencies, scripts and workflows too. This beta requires no third-party Python packages to run.
- Read [the complete skill](https://github.com/leight0nn/orbi-monitor-community/blob/e8442fa202d3e139e71282514851e4034c7fb9e8/skills/orbi-troubleshoot/SKILL.md) before enabling it. The skill ZIP should contain only `orbi-troubleshoot/SKILL.md`. Prefer reviewing the pinned download over installing a moving branch.
- Stop if you see unexpected uploads, requests for secrets, elevated permissions or instructions to disable security controls. Do not run a downloaded verification script just because the repository recommends it.

## Never upload passwords or credentials

Do not paste, attach or commit Wi-Fi passwords, router or ISP logins, API keys, access tokens, session cookies, private keys, recovery codes or `.env` files. This includes GitHub Issues, Discussions, pull requests, private support messages, AI chats and online file-checking services. Neither the app nor the skill needs credentials.

Use **Get help → Copy report**, review the text locally and share only what is needed. Remove network names, addresses, serial numbers and identifying details. Never upload router backups, raw logs, screenshots or the SQLite database. If a secret was shared, revoke or rotate it immediately and invalidate affected sessions. Deleting a post or commit alone is not enough.

## Verify the download

Before opening a file, calculate its SHA-256 locally. Compare **all 64 characters** with the matching filename in [the beta checksum list](SHA256SUMS-v0.1.0-beta.txt). Use the named [release assets](https://github.com/leight0nn/orbi-monitor-community/releases/tag/v0.1.0-beta), not GitHub's automatically generated “Source code” archives. In the download folder, use one command below. Substitute the skill filename if appropriate.

| System | Command |
|---|---|
| Windows PowerShell | `Get-FileHash -Algorithm SHA256 .\Orbi-Monitor-Community-v0.1.0-beta.zip` |
| macOS | `shasum -a 256 Orbi-Monitor-Community-v0.1.0-beta.zip` |
| Linux | `sha256sum Orbi-Monitor-Community-v0.1.0-beta.zip` |

If you downloaded all three files and the checksum list, run `shasum -a 256 -c SHA256SUMS-v0.1.0-beta.txt` on macOS or `sha256sum -c SHA256SUMS-v0.1.0-beta.txt` on Linux. Expect `OK` for each file. **On a mismatch, do not run or install the file.** Check the filename and version, then report unexplained differences without attaching private data.

A match shows that the bytes agree with the reference. It does **not** prove the code is safe or authenticate the publisher. These checksums are unsigned. A compromised account could change both files and checksums. For stronger assurance, obtain a known-good digest or full commit ID through a separate trusted channel, such as a previously reviewed offline copy or an independent reviewer.

## Independently compare the repository and release

These commands use Git and standard tools, not code from the project. Run them from the download folder in macOS Terminal, Linux or Git Bash. The fresh clone does not check out or run the app.

```sh
git clone --no-checkout https://github.com/leight0nn/orbi-monitor-community.git review
cd review
git fsck --full --strict
git rev-parse 'v0.1.0-beta^{commit}'
```

Stop on errors or if the tag does not resolve to `c194aa9b07e6d82e79b46beca4c0f91e99d79c43`. `git fsck` checks Git object integrity, not whether code is trustworthy. List every tracked path, inspect files as text and rebuild the app archive at the fixed revision:

```sh
rev=c194aa9b07e6d82e79b46beca4c0f91e99d79c43
git ls-tree -r --name-only "$rev"
git show "$rev:probes.py"
git archive --format=zip --prefix=Orbi-Monitor-Community/ -o ../rebuilt.zip "$rev"
cmp ../rebuilt.zip ../Orbi-Monitor-Community-v0.1.0-beta.zip && echo 'App ZIP matches'
```

Different Git versions or compression settings can change ZIP bytes. If they differ, pause and investigate the file list and contents before proceeding. To review subsequent changes without running them, use `git diff "$rev" origin/main`.

The optional skill was added **after** the app tag. Compare it separately using the later revision. First confirm the ZIP lists exactly one file, `orbi-troubleshoot/SKILL.md`, then compare that file:

```sh
unzip -Z1 ../orbi-troubleshoot.zip
git show e8442fa202d3e139e71282514851e4034c7fb9e8:skills/orbi-troubleshoot/SKILL.md > ../reviewed-skill.md &&
unzip -p ../orbi-troubleshoot.zip orbi-troubleshoot/SKILL.md > ../downloaded-skill.md &&
cmp ../reviewed-skill.md ../downloaded-skill.md && echo 'Skill matches'
```

## Report a suspected vulnerability privately

Examples include unintended remote access, unsafe handling of probe inputs, or private identifiers leaking into a redacted report.

1. Do not post details in public issues, comments or pull requests. If the repository offers **Security → Report a vulnerability**, use it. Otherwise use a private reporting channel explicitly published by a maintainer.
2. If neither is available, ask only for a private reporting channel in a public project thread, if available. Withhold the details until one is confirmed.
3. Privately include the affected revision, OS and Python version, impact, prerequisites and minimal steps using synthetic values. Never send credentials, raw configuration or a real database. Coordinate disclosure with maintainers before publishing a reproducer.

If you accidentally disclose data, remove it where possible, request removal of remaining copies and revoke or rotate any exposed secrets. Editing a post may not erase its history. For a router firmware vulnerability, use the vendor’s security process instead.
