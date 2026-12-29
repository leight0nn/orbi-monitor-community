# Security and privacy

Orbi Monitor is an independent project. Its community design calls for a localhost-only dashboard and no router or Wi-Fi credentials. Do not expose the dashboard through a LAN listener, proxy, tunnel or port forward. Localhost does not isolate users on a shared computer. Protect local SQLite history, backups and configuration with account permissions.

Local storage does not mean offline operation: system ping sends traffic to its targets and DNS queries can reach a resolver. Use only networks and targets you have permission to test.

## Report a suspected vulnerability privately

Examples include unintended remote access, unsafe handling of probe inputs, or private identifiers leaking into a redacted report.

1. Do not post details in public issues, comments or pull requests. If the repository offers **Security → Report a vulnerability**, use it. Otherwise use a private reporting channel explicitly published by a maintainer.
2. If neither is available, ask only for a private reporting channel in a public project thread, if available. Withhold the details until one is confirmed.
3. Privately include the affected revision, OS and Python version, impact, prerequisites and minimal steps using synthetic values. Never send credentials, raw configuration or a real database. Coordinate disclosure with maintainers before publishing a reproducer.

If you accidentally disclose data, remove it where possible, request removal of remaining copies and revoke or rotate any exposed secrets. Editing a post may not erase its history. For a router firmware vulnerability, use the vendor’s security process instead.
