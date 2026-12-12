# Test library

About 3,000 tracks covering all the DJ genres, including awkward files (odd formats, missing tags, unusual characters in names). Paddy built it by hand. No script created or changed it.

Location: `D:\Paddy\DJ_Sidekick_TestLibrary` (outside the repo)

- **Read-only.** The same rules apply as for the music library (CLAUDE.md Rule 1).
- Every slice runs here first (Rule 3).
- Checksum baseline: `python shared/checksum_check.py baseline --library test`
- Check: `python shared/checksum_check.py check --library test`

This folder in the repo holds only this README. `.gitignore` ignores everything else in it as a safety net.
