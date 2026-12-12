# DJ Sidekick - Build plan

Snapshot of the [Whiteboard](https://claude.ai/artifact/719gAnETyasN2ciywLpz7p), 12 Dec 2026.

**Approach:** reuse Mixxx's engine; build your own Python brain.
**Start this afternoon:** install Mixxx 2.5.6 (stable) and the 2.6 beta, stem one album with Demucs.

## Phases

| Phase | Time (part-time, Claude Code writing most code) | Main tasks | Done when |
|---|---|---|---|
| 1. Library brain | 6-8 weeks | Import library and tags into SQLite (Mutagen); MusicBrainz IDs; BPM, key, energy analysis; mood search with audio embeddings | Any filter returns the right tracks |
| 2. Stems | 3-4 weeks | Choose tracks to perform; stem on load with Demucs, cached; load and mix stems in Mixxx 2.6 | One track's vocal plays over another's instrumental |
| 3. AI DJ | 6-8 weeks | Plain-English request to filters (Claude API); order by key (Camelot), BPM, energy curve; export crate to Mixxx AutoDJ | "90s house warm-up, 2 hours" gives a playable set |
| 4. Own UI (optional) | 6+ months | Own front end (Tauri or Electron), or contribute to Mixxx | It feels like your app, not a toolkit |

Usable personal tool: about 4-6 months part-time. Estimates assume Claude Code and agents do the coding; the bottleneck is listening, decisions and Windows/GPU setup. Recalibrate after 2-3 weeks of phase 1.

## How the pieces fit

- **Python brain** (library, analysis, AI DJ) -> playlists and crates -> **Mixxx** (decks, mixing, stems, AutoDJ)
- **Demucs** -> stem files -> Mixxx

## Agent team

- Claude Code: main developer
- Tester: writes and runs tests
- Reviewer: checks each change
- Librarian: overnight analysis runs
- You: product owner - decide, test on real music, say what's wrong

## Watch-outs

- Scope creep: finish phase 1 first
- Windows audio and GPU setup
- GPL, if you share a modified Mixxx
- Stemming all 70k tracks costs huge disk and GPU time, so stem selectively (stem on load, cache)
