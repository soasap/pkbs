# Training videos (Team Portal > Training)

Four silent, captioned videos: Family, Matchmaker, State Coordinator, Regional Manager.
They are screenshots of the test site with a caption on each screen. To remake them after the pages change:

1. Run the site locally on port 5077 with test data (never the live database).
2. `node capture.js` - logs in as each test role and saves one JPEG per screen (edit `scenes.json` for screens and captions).
3. `python3 build_videos.py` - draws the captions, title and end cards, and writes `out/training_*.mp4` (needs ffmpeg).
4. Copy `out/training_*.mp4` to `app/static/video/`.

## Voice (D122)
`build_videos.py` writes `narration.json` (the words for each screen). On the Windows laptop:

    powershell -ExecutionPolicy Bypass -File scripts\training\make_training_voice.ps1

makes `voice\<video>_<NN>.wav` with a male Windows voice (`-List` shows the voices, `-Voice "Microsoft Mark"` picks one).
Run `build_videos.py` again: each screen then plays its voice and lasts as long as the speech. No voice file = silent screen.
