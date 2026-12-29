# Contributing to Orbi Monitor

A corrected instruction, a reproduction on another OS, or a small test is welcome. No issue is required for a small fix. For a new probe or a change to stored data, discuss the use case and privacy impact before investing in a large patch.

## Help triage a report

- Check [Support](SUPPORT.md) for the closest report type. Search existing reports first. If you find a match, add only new evidence: what differed, what you tried and whether you reproduced it.
- Separate observations from conclusions. “Orbi replies, gateway times out, DNS succeeds” is more useful than “the gateway is down.” Ask for one missing detail at a time, never a database or full log.
- For a regression, compare the last working and first failing versions under the same conditions if practical. Record unknowns rather than guessing. Route sensitive findings through [Security](SECURITY.md).

## Make and check a change

1. Work on a short-lived branch. Keep the change focused and compatible with Python 3.9+. Preserve localhost-only access and credential-free diagnosis.
2. For a bug, add a failing example when practical. Use synthetic system `ping` output, mocked DNS and a temporary SQLite database instead of live targets or personal history. Include a timeout or missing-tool case for probe changes.
3. From the repository root, run `python3 -m unittest discover -v` (Windows: `py -3 -m unittest discover -v`). Note failures, skips and any checks you could not run.
4. For manual checks, use only an authorized network. Try the affected path with and without an upstream gateway when relevant. Check that omitted targets are not counted as failures. Review report text for identifiers before sharing.
5. Review `git diff --staged` for private data. In the pull request, describe the change, how to verify it and what you actually tested. Documentation-only changes can describe a link or example check instead.

Reviews should distinguish necessary changes from suggestions. Maintainers can merge focused fixes, request revisions or explain why a proposal is out of scope. Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
