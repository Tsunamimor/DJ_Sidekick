# DJ Sidekick

A personal DJ system: Serato-style mixing and stems (via Mixxx) on top of a well-managed music library, with an AI DJ that builds sets from the library by mood, energy, BPM and key.

## Modules

| # | Module | Folder | Status |
|---|--------|--------|--------|
| 1 | Library brain | `modules/01_library_brain` | Next up: PRD done |
| 2 | Stems | `modules/02_stems` | Planned |
| 3 | AI DJ | `modules/03_ai_dj` | Planned |
| 4 | Own UI (optional) | `modules/04_own_ui` | Later, if we get that far |

## Golden rule

**Nothing in this project writes to the music files.** Picard is the only tool that changes tags. See `docs/03_Agent_Workflow_and_Guardrails.md`.

## Folders

- `docs/` - build plan, PRD, workflow, notes
- `modules/` - one folder per module, each with `src/`, `tests/`, `notebooks/`
- `shared/` - code used by more than one module (e.g. database access, config)
- `data/` - local databases, caches, logs (not in Git)
- `test_library/` - pointer to the 2,000-track test copy (music itself is not in Git)
