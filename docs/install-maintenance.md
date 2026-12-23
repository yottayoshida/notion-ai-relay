# Identify, update, and roll back an installed Relay

This guide concerns the **Relay files on disk**, not the version of an Agent's instructions retrieved from Notion. Do not update a running task's instructions halfway through a run. Where to start depends on how you installed Relay:

- With `gh skill install`, as the [README](../README.md#install) now says: the next section, checked with GitHub CLI 2.95.0, 2.103.0 and 2.108.0. `gh skill` is a preview.
- With `npx skills add`, as the README said up to version 0.2.0: [switch to the GitHub CLI](#if-you-have-used-npx-skills), or stay with `npx skills` as in [section 3](#3-skills-cli-explicit-scoped-replacement), for skills CLI **1.9.0** (Node.js 22.20+, [command reference](https://github.com/vercel-labs/skills/blob/v1.9.0/docs/commands.md)).
- By hand, from a clone, a ZIP or a copy: [section 4](#4-git-clone-zip-or-manual-copy).
- If you do not know: [section 1](#1-locate-the-copy-the-client-actually-loads).

Other versions of either CLI may differ.

## Update the usual way

1. In the project Relay is installed in, run `gh skill update notion-ai-relay --dry-run` to see whether there is a newer release.
2. Run `gh skill update notion-ai-relay` and confirm. An assistant cannot answer the question, so it adds `--all`; with the name given, that still updates only Relay. The command updates both the project's copy and one in your home directory, and replaces the whole folder. If you changed its files, back them up first as in [section 2](#2-inspect-and-back-up-before-changing-anything). If you use `npx skills` for other Skills, [back up its lock file](#if-you-have-used-npx-skills) too.
3. Start a new session and ask Relay which version it is; [section 5](#5-confirm-reload-and-diagnose-without-secrets) shows which files it loaded.

## Install another release or a commit

Move each installed `notion-ai-relay` folder outside all client Skill directories, then run the README's command for each client with `notion-ai-relay --pin <tag or full commit>` in place of `notion-ai-relay@…`, adding `--scope user` for a copy in your home directory. `gh skill update` leaves a pinned copy alone unless you add `--unpin`; it moves one installed with `@…` to the newest release. `gh` does not find the Skill in 0.1.0 and older revisions, which keep it at the repository root: use [section 4](#4-git-clone-zip-or-manual-copy) for those.

## If the install stops

Installing needs a sign-in: run `gh auth login`. Some versions, 2.95.0 and 2.103.0 among them, go ahead without one until GitHub's limit for anonymous requests, 60 an hour from one address, stops them with "API rate limit exceeded"; an install takes about a dozen. One stopped in the middle leaves a folder with files missing, which `gh skill update` takes for complete: delete that folder, then run the command again.

## If you have used `npx skills`

To move Relay from `npx skills`, which the README used up to version 0.2.0, first back up any files you changed, as in [section 2](#2-inspect-and-back-up-before-changing-anything). Then remove that copy with `npx skills remove notion-ai-relay -y`, adding `-g` for a global copy. That deletes it for every client without asking, so then run the README's command once for each client you use, adding `--scope user` for a global copy. Do not install over the old copy, by answering Yes when `gh` asks or with `--force`: files that the new version does not have would stay. Do not run `npx skills remove` afterwards either; it would delete the new copy.

`gh skill install` and `gh skill update` also write to `~/.agents/.skill-lock.json`, where `npx skills` records global copies by default (GitHub CLI 2.103.0 and skills CLI 1.12.2, 2026-12-23):

- They add Relay to it, even for a copy in one project, so a later `npx skills update -g` installs a global Relay from `main`.
- They drop the fields they do not know, so the other Skills in it lose their `ref` and `commit`, the version you had pinned them to.

To avoid both, copy the file just before each of these commands, after any `npx skills remove`, and put the copy back afterwards, or delete the file if there was none. `gh` does not need it.

## Install without the GitHub CLI

For manual installation, put the folder that holds `SKILL.md` in your client's Skill directory as a folder named `notion-ai-relay`, the `name` in `SKILL.md`, because a client may name the Skill after its folder. In a revision that has `skills/notion-ai-relay/SKILL.md`, that folder is the Skill and nothing else in the repository needs to be installed; in older revisions, 0.1.0 among them, it is the repository itself. Take it from a GitHub zip ([section 4](#zip-or-manual-copy)) or link it from a clone kept outside Skill directories ([section 4](#dedicated-git-clone)). Keep `SKILL.md` and `references/` together. `agents/openai.yaml` contains optional Codex display metadata.

## The security audit on skills.sh

This project does not offer Relay through [skills.sh](https://skills.sh): the README installs it from GitHub, and [`skills.sh.json`](../skills.sh.json) asks the site to leave it out of its listings, though a page opened by its address may remain. The site still holds audits of this repository. On 2026-12-01 Snyk's rated Relay critical for "Prompt injection detected in skill instructions" (E004): Relay told your assistant not to mention that it had skipped runs other people started. Releases 0.1.0 and 0.2.0 contain that rule; in later ones Relay [says which runs it opens](agent-retrieval.md#what-relay-says-about-other-peoples-runs). Snyk's audit of 2026-12-23, made after that change, no longer has that finding. It rated Relay high, for having the assistant pass a temporary download URL to a download command when a task needs a file (W007), and had two medium findings. [Snyk's page](https://www.skills.sh/yottayoshida/notion-ai-relay/notion-ai-relay/security/snyk) shows its latest audit, which may be newer.

`npx skills add` still finds this repository, but newer versions look up those audits first. When one is rated medium or worse, they ask before they install, with No as the default. Where they cannot ask, as when an assistant runs the command without `-y`, a critical rating stops them: they install nothing and say "Blocked due to critical security audit findings on skills.sh". Version 1.12.2 did so on 2026-12-23, before the new audit; 1.9.0 has no such check.

`gh` shows no audits, so do not switch to it only to get past that message. Read the finding and the files under `skills/notion-ai-relay/`, and check which release you are about to install: 0.1.0 and 0.2.0 contain the rule that was rated critical on 2026-12-01. If you accept that, use the [README's command](../README.md#install) or [install by hand](#install-without-the-github-cli). An assistant should ask you first.

## 1. Locate the copy the client actually loads

From the project where you use Relay, run the lines for the CLI you installed it with, or all of them if you do not know:

```bash
gh skill list --json skillName,path,scope,agentHosts,version,pinned
npx skills@1.9.0 list --json
npx skills@1.9.0 list -g --json
```

The output includes each installed `path`, scope, and client. Inspect the selected client's Skill inventory too: a project copy can coexist with a global copy. Common paths are `.claude/skills/notion-ai-relay` for Claude Code and `.agents/skills/notion-ai-relay` for Codex, relative to the project or home directory. These are examples, not proof of which copy loaded. Other clients have different discovery rules. Resolve symlinks before comparing or backing up files:

```bash
skill='/absolute/path/from/the/inventory/notion-ai-relay'
python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$skill"
```

For manual installs, find the folder through the client's inventory/configured Skill directories rather than assuming that `list` discovers every custom location. Keep the directory name `notion-ai-relay` and `SKILL.md`, `references/`, and any client metadata together.

### Determine the revision, without guessing

| Installation | Evidence to inspect | What it establishes |
|---|---|---|
| GitHub CLI | `github-ref` and `github-tree-sha`, which it writes under `metadata` in the installed `SKILL.md` | The tag, branch or commit it installed, and the Git tree of the Skill's folder there. Edits made afterwards change neither. |
| skills CLI, project scope | `skills-lock.json` in the project; entry `skills["notion-ai-relay"]`, plus `list --json` status | `source` and `ref` record the requested source, and skills CLI 1.9.0 also records `commit`, the commit it installed. A full commit ref pins it; `main` or a tag alone is not an immutable revision. `tracked` means installed content matches the lock hash, not that a client loaded it. |
| skills CLI, global scope | `list -g --json`, installation receipt, and comparison with a pinned snapshot below | Do not infer a commit from the directory name or assume the project lock describes a global copy. |
| Dedicated Git clone | Commands below | HEAD identifies the checkout; a dirty checkout is that revision **plus local changes**. |
| ZIP or manual copy | Saved full commit/download URL and comparison with a pinned snapshot | A branch-named ZIP or copied folder without provenance has **unknown revision** until checked. Matching files establishes content equivalence, not unique commit identity. |

Only run these Git commands after confirming that the resolved directory is the `skills/notion-ai-relay` folder of a dedicated clone, or the clone itself for a revision without that folder, and that `--show-toplevel` prints that clone; otherwise Git may report the containing project's HEAD:

```bash
git -C "$skill" rev-parse --show-toplevel
git -C "$skill" rev-parse HEAD
git -C "$skill" status --short
```

To check a claimed commit independently, download/extract its archive as in section 4, then compare it with the resolved installed directory:

```bash
diff -ru --exclude=.git "$snapshot" "$skill"
```

Here `snapshot` is the folder holding `SKILL.md` in the extracted `notion-ai-relay-<full-commit>` directory, chosen as in section 4. Exit 0 means equal files; exit 1 means differences to inspect. A copy from the GitHub CLI always differs in the frontmatter of `SKILL.md`, which it rewrites to add the source. Installers may omit files such as `metadata.json` or Git internals; do not dismiss changes in `SKILL.md`, `references/`, or `agents/`. An old or absent CLI lock cannot reconstruct a lost commit. Record `unknown` rather than inventing a version. `metadata.version` in `SKILL.md` names the release only for a copy installed from that release's tag; a copy of `main` carries the version of the last release before it. The YAML `name` and Notion configuration versions are not Relay revision identifiers.

## 2. Inspect and back up before changing anything

Stop if the directory or scope is not the intended one. Review the diff against the recorded snapshot (and `git diff`/untracked files for a clone). CLI `modified` or `untracked` is a reason to inspect, not permission to discard edits. Even a `tracked` copy should be backed up before replacement.

Create a new backup directory **outside all client Skill directories**; the following assumes it does not already exist:

```bash
backup='/absolute/path/outside/skill-directories/relay-backup-YYYYMMDD-HHMMSS'
mkdir "$backup"
cp -RL "$skill" "$backup/notion-ai-relay"
# For a project CLI installation, from the project root:
if test -f skills-lock.json; then cp skills-lock.json "$backup/skills-lock.json"; fi
```

`cp -RL` saves the contents, including symlink targets, rather than just a link. Also record the original link target, installed path, scope, installer version, and full commit if known. Do not put these notes or backups containing local instructions in a public repository. For a dedicated clone, `$skill` may be its `skills/notion-ai-relay` folder, so back up the clone itself too, including `.git`, and keep that backup private. Do not use `reset --hard`, `clean`, or a blanket all-skills update to resolve local edits. Reapply only reviewed local changes after an update; they make the result a modified revision.

## 3. skills CLI: explicit, scoped replacement

The following example updates **one project-scoped Claude Code copy** and leaves it with `npx skills`; to move it to the GitHub CLI, see [above](#if-you-have-used-npx-skills). Substitute the same client you originally selected (`codex` for Codex). For global scope, add `-g` to **both** installation commands and verify `list -g`. Do not mix scopes or change copy/symlink mode unintentionally. This example explicitly uses copies; retain your original mode if different.

Choose and review a full commit first; do not paste the placeholder literally:

```bash
target='<reviewed-full-commit>'
npx skills@1.9.0 add "yottayoshida/notion-ai-relay@$target" \
  --skill notion-ai-relay -a claude-code --copy -y
npx skills@1.9.0 list --json
```

`-y` permits replacement without another prompt: use it only **after** the backup and diff review above. Check the exit status, installed path, content, and lock `ref`, not just the success banner. To roll back, run the same `add` command with the previously recorded full commit. Then compare with its snapshot and perform section 5 again. If local edits were part of the old installation, a commit rollback does not restore them: recover/review them from the backup separately.

The CLI also offers `check` and `update notion-ai-relay -p` (or `-g`). `check` can exit 1 for updates or local changes; that is not proof of a broken install. It does not report a newer release for a copy pinned to a tag, such as the one version 0.2.0's README installs; see the [releases page](https://github.com/yottayoshida/notion-ai-relay/releases). For a reproducible change or rollback, use explicit pinned `add` as above rather than assuming `update` selects the commit you intended. Never use unqualified `update` to maintain just Relay.

If the network is unavailable, keep the current installation or restore the saved contents into the same resolved destination after moving the replaced copy aside. Preserve the original link arrangement. Restore a backed-up project lock only if no other skills' lock entries have changed meanwhile; otherwise reconcile just Relay's entry. A file restore is not evidence that the client has reloaded it.

## 4. Git clone, ZIP, or manual copy

### Dedicated Git clone

After the backup, ensure `git status --porcelain` is empty, including untracked files. If not, stop and preserve/reconcile the changes; do not force a checkout. For a clean clone at `$clone`:

```bash
git -C "$clone" fetch origin
git -C "$clone" switch --detach "$target"
git -C "$clone" rev-parse HEAD
git -C "$clone" status --short
```

In a revision that has `skills/notion-ai-relay/`, the Skill is that folder, so keep the clone outside Skill directories and make the client's `notion-ai-relay` a symlink to it, as the skills CLI does for Claude Code; a copy of the folder cannot be updated with git. A clone of an older revision, 0.1.0 among them, is often the Skill folder itself. Switching it to a revision with `skills/notion-ai-relay/` moves `SKILL.md` one level down, and the client may stop finding Relay: before switching, take the backup in section 2, move the clone out of the Skill directory and put the symlink in its place. Switching back to a revision without that folder needs the link to point at the clone itself. Confirm afterwards that the resolved `$skill` holds `SKILL.md`.

A detached checkout is intentional: updates will not silently follow a moving branch. Roll back by repeating with the recorded previous full commit. Confirm the remote is the expected repository before fetching. A manual copy inside a larger Git project is **not** a dedicated clone; use the snapshot method instead.

### ZIP or manual copy

Use a full commit rather than `main.zip`. Work in a new staging directory outside Skill discovery:

```bash
staging='/absolute/path/to/new-staging-directory'
mkdir "$staging"
curl -fL "https://github.com/yottayoshida/notion-ai-relay/archive/${target}.zip" \
  -o "$staging/relay.zip"
unzip -q "$staging/relay.zip" -d "$staging"
snapshot="$staging/notion-ai-relay-$target/skills/notion-ai-relay"
test -f "$snapshot/SKILL.md" || snapshot="$staging/notion-ai-relay-$target"
test -f "$snapshot/SKILL.md" && test -d "$snapshot/references"
```

Continue only if every command succeeds. Review the staged files and record the full commit. Move the old installed directory to a unique holding path outside Skill discovery, then copy the **whole** snapshot to the original path, named `notion-ai-relay`. Do not overlay new files on old files: removed references would survive. If the destination is a symlink, replace the resolved content deliberately and preserve the link; do not accidentally replace the link alone. Compare installed files with the snapshot afterward.

Rollback uses the same procedure with the previous pinned snapshot, or moves the replaced directory aside and restores the complete backup to the same destination. For a copy with unknown provenance, report “restored backup, revision unknown,” not a guessed commit.

## 5. Confirm reload, and diagnose without secrets

Disk verification and client loading are separate checks:

1. Check the final path, full commit/lock entry and any remaining diff. Ensure no stale project/global duplicate is being selected.
2. End the old conversation and start a fresh client session in the same project. Use that client's documented Skill reload/discovery interface if available; do not assume that replacing files refreshes an existing conversation.
3. Inspect its Skill inventory, then explicitly invoke `notion-ai-relay` for a **read-only diagnostic with no Notion access or external writes**: ask it to read the installed `SKILL.md` and a local reference and identify their paths. Use file-read/tool traces to confirm the resolved paths and contents match the snapshot. A claimed version in the assistant's answer alone is not proof. This check needs no MCP connection.
4. If the client cannot expose loaded paths/content, mark reload **unverified**. Report that limitation rather than claiming compatibility. Live MCP operation requires a separate, authorized test; file loading does not prove connectivity or write/read-back support.

For support, provide only client name/version, model identifier, Relay version and full commit (or unknown/modified), scope, installer version, whether fresh-session loading was observed, and the connection's **capabilities** (for example, listing, full-page reads, writes, and read-after-write). Redact usernames/private paths. Do not send tokens, credential stores, business page contents, or complete conversation logs.

## Validation and limits

See [isolated maintenance checks](../tests/install-maintenance/README.md) for reproducible update/rollback tests and the exact tested revisions. These tests exercise installation files, not a client's Skill discovery or Notion connection. Both tested revisions predate the move to `skills/notion-ai-relay/`: the manual steps for that folder, and moving a clone across the move, are not covered. Nor are the GitHub CLI's commands, which were run by hand on 2026-12-23. No client reload or live MCP compatibility is claimed by this guide.
