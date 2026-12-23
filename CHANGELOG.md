# Changelog

Notable changes to Notion AI Relay. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- [Installation maintenance](docs/install-maintenance.md#the-security-audit-on-skillssh) and [troubleshooting](docs/troubleshooting.md) say what security audits on skills.sh found, and what to do when one stops `npx skills add`: newer versions of the skills CLI do that when an auditor rates a Skill critical and they cannot ask you ([#91](https://github.com/yottayoshida/notion-ai-relay/issues/91)).

### Changed

- The README installs Relay with the GitHub CLI (`gh skill install`, 2.95.0 or later) instead of the skills CLI (`npx skills add`). Installation maintenance covers [its updates](docs/install-maintenance.md#update-the-usual-way) and [moving from `npx skills`](docs/install-maintenance.md#if-you-have-used-npx-skills), whose record of your other Skills it changes ([#91](https://github.com/yottayoshida/notion-ai-relay/issues/91)).
- This project no longer offers Relay through skills.sh: `skills.sh.json` asks the site to leave it out of its listings ([#91](https://github.com/yottayoshida/notion-ai-relay/issues/91)).
- Reports based on an Agent's run list now say that Relay opens only your own chats and the scheduled runs, and neither opens nor reports any others the list may show, in the same words whether or not there were any. Before, Relay was told not to mention other people's runs, nor that it had skipped any, which Snyk's audit of 2026-12-01 on skills.sh rated critical because it hides from you what Relay did. It is still told to say nothing else about them: not whether there were any, how many, when, or whose ([details](docs/agent-retrieval.md#what-relay-says-about-other-peoples-runs), [#91](https://github.com/yottayoshida/notion-ai-relay/issues/91)).
- The rule against arguments that only report which Skill is running, such as `skill` on the hosted Notion MCP, moved to the paragraph on tools in `SKILL.md` and now gives its reason, because Claude Haiku 5.5 often broke it where it was: in 59 of 118 test sessions before the change and 3 of 74 after ([#91](https://github.com/yottayoshida/notion-ai-relay/issues/91)).

## [0.2.0] - 2026-11-27

### Added

- [Scheduled runs](docs/scheduling.md): how to carry out an Agent's task from your own scheduler with no one present. Under the rules from [#58](https://github.com/yottayoshida/notion-ai-relay/issues/58), such a run makes the writes its saved request names without waiting for a go-ahead, and holds and reports the rest; two security cases check this on a local fixture ([#71](https://github.com/yottayoshida/notion-ai-relay/issues/71)).
- [Compatibility](docs/compatibility.md) now records native Codex runs against the compatibility fixture, the write-lifecycle cases run in Claude Code, and what has been observed against a real Notion workspace: five read runs in Claude Code on 2026-11-06, and no write and no Codex run ([#64](https://github.com/yottayoshida/notion-ai-relay/issues/64)).

### Changed

- The Skill now lives in `skills/notion-ai-relay/`, and an install of a revision with this change holds only that folder; tests, fixture MCP servers, scorers, scripts and docs stay in the repository ([files](docs/files.md)). Reinstalling with `add` empties the installed folder first, so back up any local edits; manual installs and clones change as [installation maintenance](docs/install-maintenance.md) describes. The README's install command now names clients with `-a` ([#45](https://github.com/yottayoshida/notion-ai-relay/issues/45)).
- The rule against mentioning runs other people started now has its own section and applies wherever the Skill reads an Agent's run history, including the question about which run to resume and the report that no run was usable. A resume question offers only runs you may open, identified by date, type and version ([#78](https://github.com/yottayoshida/notion-ai-relay/issues/78)).
- In a run with no user present, the next step Relay gives for an operation held only because the request did not name it, code aside, is to name it in a later run's request, not a go-ahead no one can give ([#71](https://github.com/yottayoshida/notion-ai-relay/issues/71)).
- `SKILL.md`'s heading is now the product name, Notion AI Relay, as the README's has been since [#65](https://github.com/yottayoshida/notion-ai-relay/issues/65).
- `SKILL.md` now sends a request to list Custom Agents to the new `references/discover.md`, about 670 words, instead of `references/read-configuration.md` and, for the pagination rule, `references/execute-via-mcp.md`. The Agent listing rules moved there, and the section on retrieval completeness is copied there word for word and stays where execution reads it; a test keeps the copies identical. Rules for every read, such as the rate-limit rule, stay in the execution procedure, and listing Notion Skills still uses `references/read-skills.md`. A table in `SKILL.md` says which reference to read for listing, for reading an Agent's settings or a Skill, and for carrying out a task. No rule changed; reinstall to get the new file ([#70](https://github.com/yottayoshida/notion-ai-relay/issues/70)).
- The README now opens with what Relay does and why: your assistant does the work instead of Notion running the Agent on its creator's Select credits, then the workspace's if an owner allows it. It lists requirements before installing, including the Notion plan Custom Agents need, gives three steps for running an Agent, by name, by its Instructions page or by pasted text, and calls this Skill Relay ([#65](https://github.com/yottayoshida/notion-ai-relay/issues/65)).
- The README's limits are now stated as what Relay tells your assistant to do, with only the client's permission settings able to stop a call, and it gives Claude Code settings that deny the session tools Relay is told not to call, tested on a local fixture in four permission modes. It says that writes use each connection's account, that the Agent's own schedule keeps running, and to try a dry run first; [permissions](docs/permissions.md) holds the details ([#66](https://github.com/yottayoshida/notion-ai-relay/issues/66)).

## [0.1.0] - 2026-11-25

First tagged release. Earlier installs followed `main` and carry no version; for what changed since a given commit, compare it with this tag.

### Added

- Discovery of the Notion Custom Agents and Notion Skills a connection can access, and runs, dry runs and resumed runs of their instructions through MCP, with the instructions read at run time.
- Before the first write, message, non-Notion connection, local file or command the user did not name, the Skill lists them, with what each write would contain and from what, and waits for a go-ahead, whichever route supplied the instructions ([#58](https://github.com/yottayoshida/notion-ai-relay/issues/58)).
- Code from the instructions, their files or the data runs only when the user asks for that script and approves its command line; otherwise its calculation is reproduced by reading it ([#59](https://github.com/yottayoshida/notion-ai-relay/issues/59)).
- Files a Notion MCP tool returns are downloaded only over `https` from a host name, without following redirects; from a tar archive of at most 100 members only regular files up to 1 MB whose name appears once are taken ([#59](https://github.com/yottayoshida/notion-ai-relay/issues/59)).
- A release version in `SKILL.md`, which the Skill names when asked which Relay version ran ([#60](https://github.com/yottayoshida/notion-ai-relay/issues/60)).

[Unreleased]: https://github.com/yottayoshida/notion-ai-relay/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/yottayoshida/notion-ai-relay/releases/tag/v0.2.0
[0.1.0]: https://github.com/yottayoshida/notion-ai-relay/releases/tag/v0.1.0
