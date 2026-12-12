# Week 0 checklist – guardrails (slice 0)

Tick each step off in order. Slice 0 is done when **step 7 passes and step 6's baseline is saved**.
Each step is something only Paddy can do, unless it's marked *(Claude)*.

## 1. Backup (guard D1)
- [ ] Make a full backup of the music library (e.g. NAS snapshot plus an offline drive).
- [ ] Restore 3–5 albums from it to a **different** folder and check they play. Then delete that restored folder.
- [ ] Note the date here: ________ (repeat quarterly)

## 2. Test library (guard D5)
- [x] About 3,000 tracks copied by hand into `D:\Paddy\DJ_Sidekick_TestLibrary`: all DJ genres plus awkward files (odd formats, missing tags, unusual characters in names).

## 3. Read-only Windows account (guard D2)
- [x] Local standard user `djbrain` created.
- [ ] Lock the test library for `djbrain`. Open **PowerShell as Administrator** and run:

  ```powershell
  icacls "D:\Paddy\DJ_Sidekick_TestLibrary" /grant "djbrain:(OI)(CI)RX"
  icacls "D:\Paddy\DJ_Sidekick_TestLibrary" /deny  "djbrain:(OI)(CI)(W,D,DC)"
  ```
  - The first line lets `djbrain` read and list everything.
  - The second line explicitly **denies** writing, deleting and creating. This is needed because drives often allow every signed-in user to write by default, and a deny always beats an allow.
  - This changes only folder permissions, never the music files' contents or dates.
- [ ] Do the same two lines for the full music library folder once its path is known.
- [ ] Give `djbrain` normal access to the project folder so code can run and write to `data/`:
  ```powershell
  icacls "D:\Paddy\GitHub\DJ_Sidekick" /grant "djbrain:(OI)(CI)M"
  ```
- [ ] (Needed for slice 4) Let `djbrain` read, but not write, the Mixxx folder:
  ```powershell
  icacls "C:\Users\paddy\AppData\Local\Mixxx" /grant "djbrain:(OI)(CI)RX"
  icacls "C:\Users\paddy\AppData\Local\Mixxx" /deny  "djbrain:(OI)(CI)(W,D,DC)"
  ```
- [ ] Check it: `icacls "D:\Paddy\DJ_Sidekick_TestLibrary"` should show a `DENY` line for `djbrain`.
- [ ] From now on, start Claude Code as `djbrain`: `runas /user:djbrain powershell`, then `cd D:\Paddy\GitHub\DJ_Sidekick` and `claude`. You'll need to sign in to Claude Code and set up Python once as that user. Check with `whoami`.

## 4. Claude Code permissions (guard D3) *(Claude – done in repo)*
- [x] `.claude/settings.json` disables bypass mode and denies edit, write, delete and move on the test library and the Mixxx folder.
- [ ] Add the full music library path to the deny rules once it is known.
- [ ] Check: in a new session, bypass / "skip permissions" mode is not offered.

## 5. Paths and config
- [ ] Copy `config\local.example.toml` to `config\local.toml` (git-ignored) and fill in `music =` when ready.
- [ ] Fill the music library path into the `CLAUDE.md` paths table.

## 6. Checksum baseline (guard D4) – test library first
Run as `djbrain`, from the project folder:
```powershell
python -m unittest discover -s shared/tests -v          # all tests should pass
python shared/checksum_check.py baseline --library test  # hashes ~3,000 files; Ctrl+C is safe, re-run to resume
python shared/checksum_check.py check --library test     # must print "OK: all N files unchanged."
```

## 7. Deliberate write attempt (proves D2) – the slice 0 "done when"
As `djbrain`, pick any one file in the test library:
```powershell
python shared/write_guard_test.py "D:\Paddy\DJ_Sidekick_TestLibrary\<some folder>\<some track>"
```
- [ ] Both attempts are shown as `refused (good)`, and it ends with `WRITE GUARD PASS`.
- If it says `FAIL`, nothing was written, but the permissions in step 3 are not working. Recheck them before going further.

## 8. Full library baseline – only when Paddy says so
- [ ] `python shared/checksum_check.py baseline --library music`. It can run overnight and resumes if stopped.

## Git (guard D8)
- [x] All code is in Git. Commit after each slice; never push unless Paddy asks.
