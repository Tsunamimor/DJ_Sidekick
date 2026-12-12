# PRD – Library Brain (Phase 1)

Dec 11, 2026 · @Paddy McPhillips

## Summary

Phase 1 builds a local "library brain": a web app on Paddy's Windows PC that finds any track in a DJ-able subset of the \~70k-track library in seconds, builds DJ-ready crates by BPM, key, energy and mood, and exports them to Mixxx and .m3u8. It reads the music files and never writes to them. All results live in its own database, which can be deleted and rebuilt at any time.

This is the first of four phases of a personal AI DJ system: library brain, stems, AI DJ, then a fuller interface. Plain-English AI search and stems are deliberately left for later phases.

## Users and use cases

One user: Paddy, as a home DJ preparing sets in Mixxx. Three jobs matter in phase 1:

1. **Find tracks fast.** "Everything between 120 and 126 BPM in A minor or compatible keys", "disco from 1977–1982", "tracks by this artist I haven't crated yet".
2. **Build DJ-ready crates.** Filter by genre, BPM range, key compatibility (Camelot wheel) and energy, then save the result as a Mixxx crate and an .m3u8 playlist.
3. **Mood and vibe discovery.** Filter by mood label ("dark", "uplifting") or pick a track and find others that sound like it.

The DJ-able subset is defined by genre tag: house, techno and electronic; disco, funk and soul; hip hop and R\&B; pop, rock and indie; drum and bass and reggae. Genre tags are treated as reliable and used as they are.

## Requirements

**Library scan**

- R1. Scan the music folders and read existing tags (artist, album, title, genre, year, MusicBrainz IDs where present) into a local SQLite database.
- R2. Rescans pick up only new, changed or removed files, so a repeat scan of the subset takes minutes, not hours.
- R3. Unreadable or odd files are logged and skipped, never "fixed".

**Audio analysis**

- R4. Analyse BPM, musical key (stored with its Camelot code) and energy for every track in the subset, on the processor (no GPU needed).
- R5. Read Mixxx's own BPM and key values from its database (read-only) and flag tracks where the two disagree beyond a set tolerance, for Paddy to check.
- R6. Analysis runs as a batch job that can be stopped and resumed overnight.

**Mood**

- R7. Assign each track one or more labels from an editable mood list, starting with: energetic, chilled, dark, uplifting, groovy, melancholic.
- R8. Paddy can override any label; his choice always wins and survives re-analysis.
- R9. "Sounds like": pick a track and get the 25 most similar tracks, based on audio embeddings.

**Search and crates**

- R10. A local web app (in the browser, on this PC only) with filters for genre, year, BPM range, key and compatible keys, energy and mood, combinable freely.
- R11. Results appear within about 2 seconds.
- R12. Save any result as a crate, exported as both a Mixxx crate and an .m3u8 playlist.

## Out of scope for phase 1

Ideas outside this list go on a "later" list, not into the code.

- Writing, editing, renaming, moving or deleting any music file, ever (see Data safety).
- Tag correction and MusicBrainz matching: Picard remains the tool for that.
- Plain-English AI search and set building (phase 3).
- Stem separation (phase 2).
- Tracks outside the DJ-able genres.
- Building into Mixxx itself, or a packaged desktop app.
- Use from other devices, the cloud or the internet.

## Data safety

The library brain never writes to music files. Picard is the only tool that changes tags, and the brain's database is disposable. Every guard below is a requirement, and each one stops a mistake the others might miss.

| # | Guard | How it works | Checked |
| --- | --- | --- | --- |
| D1 | Tested backup | Full library backup restored successfully for a sample of albums before any code runs | Once in week 0, then quarterly |
| D2 | Windows read-only account | Claude Code and the brain run under a Windows user with read-only permission on the music folders | Week 0; a write attempt must fail |
| D3 | Claude Code permissions | Edit, write, move and delete denied on music paths; "skip permissions" mode never used | Every session |
| D4 | Checksum manifest | Fingerprint of every music file recorded before work starts and compared after each run | After every run; any change stops work |
| D5 | Test library first | Every slice runs on a 2,000-track copy, a mix of all genres including awkward files, before the real library | Every slice |
| D6 | Read-only code rule | Files opened for reading only; the reviewer agent rejects any code that opens music files for writing | Every change |
| D7 | Mixxx database read-only | Mixxx's database is read from a copy, never written | Every scan |
| D8 | Git | All code in version control, so any change can be undone | Every commit |

"Damaged" includes a file whose contents change, and a track that becomes mislabelled or unsearchable in other tools.

## Success criteria and acceptance tests

Phase 1 is done when all five tests pass on the full DJ-able subset. The tester agent automates what it can; Paddy judges the rest by ear.

| Criterion | Acceptance test | Pass mark | Who checks |
| --- | --- | --- | --- |
| Zero files changed | Checksum manifest compared after every scan and analysis run | 100% of files unchanged, every run | Tester agent |
| Find any track in seconds | 20 typical searches mixing several filters | Each returns within 2 seconds with the expected tracks | Tester agent + Paddy |
| Crates I'd actually play | Build 5 crates (e.g. 30 house tracks at 122–126 BPM, compatible keys), load them in Mixxx | All load; Paddy would play at least 80% of the tracks as chosen | Paddy |
| Mood search feels right | Spot-check mood labels and "sounds like" results on 50 random tracks | Paddy agrees with at least 40 of 50 | Paddy |
| BPM and key are trustworthy | Compare brain vs Mixxx on the subset | Under 10% of tracks flagged; 30 flagged tracks checked by ear show which source to trust | Paddy |

## Constraints and technical choices

The choices favour free, permissively licensed tools that run on the processor, so nothing here blocks a product later. Claude Code may propose alternatives in plan mode, with reasons.

| Area | Choice | Why |
| --- | --- | --- |
| Computer | Windows PC, music on the internal drive, no GPU assumed | Paddy's setup; check Task Manager → Performance → GPU before phase 2 |
| Language | Python via Anaconda; `python`, not `python3` | Existing environment and habits |
| Database | SQLite, a single file | No server to run; easy to delete and rebuild |
| Tag reading | Mutagen | Reads all common formats, permissive licence |
| Analysis | librosa for BPM, key and energy | Permissive licence (Essentia avoided: AGPL) |
| Embeddings | A small open audio-embedding model run on the processor, chosen in plan mode | Needed for mood and "sounds like"; must be licence-checked |
| Web app | Python backend with a simple browser front end, local only | Can later be wrapped as a desktop app or tied to Mixxx |
| Exports | Mixxx crates plus .m3u8 playlists | Mixxx for DJing, .m3u8 for any player |
| Development | Claude Code: main builder plus tester, reviewer and librarian agents | Agent workflow agreed for this project |

Notebooks remain a development tool for exploring results, not the end-user interface. The project rules (CLAUDE.md) repeat the Data safety guards so every Claude Code session starts with them.

## Slice plan

Eight slices over roughly 6–8 weeks of part-time work. Each runs plan → build → tester → reviewer → Paddy's check → checksum pass → commit, and finishes on the test library before touching the real one.

0. **Week 0: guardrails.** Tested backup, read-only Windows account, Claude Code permissions, checksum script, 2,000-track test library, Git repo, CLAUDE.md. *Done when:* a deliberate write attempt on a music file fails and the checksum baseline is saved.
1. **Scanner.** Read tags into SQLite; rescans handle new, changed and removed files. *Done when:* every test-library track is in the database and the checksums are unchanged.
2. **Basic search.** Web app with genre, artist, year and text filters. *Done when:* the 20 test searches return correct results within 2 seconds.
3. **BPM, key and energy.** librosa analysis as a resumable batch job, with Camelot codes. *Done when:* every test track has values and a stopped run resumes cleanly.
4. **Mixxx comparison.** Read Mixxx's values from a copy of its database and flag disagreements. *Done when:* a flagged list appears in the web app.
5. **Crates and export.** BPM, key-compatibility and energy filters; save as Mixxx crate and .m3u8. *Done when:* an exported crate loads and plays in Mixxx.
6. **Mood and "sounds like".** Embeddings, mood labels with overrides, the similar-tracks view. *Done when:* the 50-track spot-check reaches 40 of 50 on the test library.
7. **Full subset run.** Overnight scan and analysis of the DJ-able subset; librarian agent reports gaps and oddities. *Done when:* all five acceptance tests pass.

## Decisions deferred

These are noted now so phase 1 doesn't close them off by accident.

- **Mixxx integration.** The goal is for the brain to feel part of Mixxx eventually. Building into Mixxx itself means GPL licensing for the combined code; staying a separate app linked by crates, files or MIDI/OSC keeps options open. Decide before phase 4, with IP advice if productising.
- **Productising.** Any library added in phase 1 must have a licence compatible with a possible commercial product.
- **GPU.** Confirm whether the PC has a usable GPU before phase 2 (stem separation on load).
- **Plain-English search.** Needs a Claude API key and a small running cost; scoped in phase 3.
- **Writing back to files.** Not planned. Revisiting it would need its own PRD with dry runs, backups and undo.
