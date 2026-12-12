# Agent workflow and guardrails

## Golden rule

The library brain never writes to music files. Picard stays the only tag writer. The brain reads files and writes only to its own database, so a mistake costs a database rebuild, never a damaged track. "Damaged" also means mislabelled or unsearchable.

## Week 0 - guardrails before any code

1. **Verified backup** (e.g. NAS snapshot plus an offline copy). Restore a few albums to prove it works.
2. **Checksum manifest**: fingerprint every music file; re-check after every session. Any unexpected change stops work.
3. **Read-only Windows account**: Claude Code runs under a user with read-only permission on the music folders.
4. **Claude Code permissions**: deny edit/move/delete on music paths; never use "skip permissions" mode.
5. **Test library**: ~2,000 tracks across all DJ genres, including awkward files. Every slice runs here first.
6. **Git** for all code.

## Agents (one main session + three helpers)

| Agent | Role | Access |
|---|---|---|
| Main session (you + Claude Code) | Builder; works through the plan slice by slice | Code only |
| Tester | Writes and runs tests on the test library; checks checksum manifest after every run | Read-only on music |
| Reviewer | Checks each change against PRD and guardrails; flags any code opening files for writing | Read-only |
| Librarian (later) | Runs long analysis overnight; reports gaps, duplicates, oddities | Read-only on music |

## Pipeline per slice

Plan (you approve) -> build -> tester -> reviewer -> you check real results -> checksum check -> commit.

## Planning

Use Claude Code **plan mode** (read-only) with the PRD before any code. Keep standing rules in `CLAUDE.md` at the project root (read-only rule, music paths, test library location, Windows/Anaconda: use `python`, not `python3`).
