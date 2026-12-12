# Notes: stems, Mixxx and licensing

## On-the-fly stems

- Realistic: VirtualDJ, Serato, rekordbox and djay all do it; Mixxx is working towards it (2025 project converting Demucs v4 to ONNX).
- **Recommended: stem on load.** When a track hits a deck, separate the whole song in the background and cache the result. Feels live, works with Demucs today, avoids stemming all 70k tracks.
- True streaming separation (low-latency, during playback) is research-level; revisit after phase 3.
- Needs a decent NVIDIA GPU (or Apple Silicon). Check Task Manager -> Performance -> GPU before phase 2.

## Mixxx at a glance

- Free, open source (GPL), Windows/macOS/Linux. Stable 2.5.6; 2.6 is beta and adds stem playback (NI .stem.mp4; you create the stems).
- Up to four decks, sync, key detection, keylock, loops, hot cues, slip mode, samplers, effects.
- Library: crates, playlists, history, BPM/key analysis; imports iTunes, rekordbox, Serato, Traktor libraries. No MusicBrainz-style tag editing.
- AutoDJ: simple queue with crossfades - the natural place for the AI DJ to plug in.
- Controller mappings (MIDI/HID, JavaScript), vinyl control, recording, Icecast/Shoutcast broadcasting, skins.

## Licensing (not legal advice - check with an IP solicitor before selling)

- Modifying Mixxx or building code into it -> anything distributed must be GPL with source available; can't use the Mixxx name.
- Keeping the brain a **separate program** talking to unmodified Mixxx (playlists, files, MIDI/OSC) usually lets it stay proprietary. Design it this way from day one.
- Fully commercial later -> own engine on a commercially licensed framework (e.g. JUCE).
- Library choices: Demucs and librosa are permissive; **Essentia is AGPL** (commercial licence available) - prefer librosa.
- Middle path: open-source app, paid cloud AI DJ features.
