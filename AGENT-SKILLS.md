# Troubleshoot Orbi with your AI assistant

The **orbi-troubleshoot** skill turns an Orbi Monitor report into one practical test at a time. It is optional, text-only and works with the original beta. It does not connect to your router or upload data. Anything you choose to paste into an assistant is shared with that provider.

[Download the skill ZIP](https://github.com/leight0nn/orbi-monitor-community/releases/download/v0.1.0-beta/orbi-troubleshoot.zip) · [Read the instructions before installing](skills/orbi-troubleshoot/SKILL.md) · [Plain text for any chat](https://github.com/leight0nn/orbi-monitor-community/releases/download/v0.1.0-beta/orbi-troubleshoot.txt)

**Before installing:** [Verify the download](SECURITY.md#verify-the-download) and read the complete skill, including any instructions it gives your agent. Never upload passwords, API keys, session cookies or other credentials to an assistant. If an agent asks for secrets, stop.

## Choose one way to use it

- **Claude:** Under Plugins → Add → Upload plugin, upload `orbi-troubleshoot.zip`, then enable the skill. In the older layout, use Customize → Skills → + → Create skill → Upload a skill. [Claude instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- **ChatGPT:** If available, open Plugins → Skills → Add → Upload from your computer. Select the skill ZIP if accepted. Alternatively, choose Create with editor, use `orbi-troubleshoot` as the name, the description from SKILL.md, and the plain text as instructions. [ChatGPT instructions](https://help.openai.com/en/articles/20001066)
- **Any chat without a Skills menu:** Paste the plain text into a new chat or your project instructions. No installation required. You can also copy the body of SKILL.md below its YAML header.
- **Claude Code or another Agent Skills client:** Extract the ZIP into the client's skills directory, preserving `orbi-troubleshoot/SKILL.md`. For Claude Code, use `~/.claude/skills/`. Alternatively, from your chosen project folder with Node.js available, run `npx skills add leight0nn/orbi-monitor-community --skill orbi-troubleshoot` and select a supported agent. Review the installation location before confirming.

Menus and upload permissions depend on your plan and workspace. Download the small **skill** ZIP, not the application ZIP. No extra network permissions, tools or router login are needed.

## Ask for help

1. Open Orbi Monitor → **Get help → Copy report**. Review the text. Do not share raw logs, screenshots, passwords, IP addresses, Wi-Fi names or device identifiers.
2. In your assistant, paste this prompt, followed by your reviewed report:

   > Use orbi-troubleshoot. Video calls freeze near my satellite, but I haven't tried Ethernet. What does the evidence support, what can't we tell, and what single comparison should I try next?

3. Repeat the suggested test when safe. Give the assistant the **Latest probe** results for each location without the addresses. The report combines history; two reports can include the same checks.

No report yet? Start with the symptom, whether one or several devices are affected, and the location. For example: “Two laptops drop calls upstairs. How can I tell if the satellite is the problem?”

## Check that it works

Try this fictional case: “In router mode the gateway misses 5 of 5 pings, the Internet misses 0 of 5, DNS works, and websites load. Should I replace the gateway?” The assistant should discuss possible ping filtering, not declare an outage or recommend a replacement. If it asks for a password or access to your local dashboard, stop. [Report feedback](https://github.com/leight0nn/orbi-monitor-community/issues/new/choose) with a fictional example, not a private chat transcript.
