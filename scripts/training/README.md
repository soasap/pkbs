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

## Suresh garu's own voice, many languages (D126)
`.env` on the laptop holds `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` (Starter plan, Instant Voice Clone).

    python scripts/training/make_voice_elevenlabs.py            # English + every narration_<lang>.json
    python scripts/training/make_voice_elevenlabs.py --lang te  # one language

Writes `voice/<lang>/*.mp3`; only screens whose words changed are spoken again (saves credits).
Words: `narration.json` (English, written by build_videos.py) and `narration_te.json` (Telugu). A new language =
a new `narration_<code>.json` with the same "file" keys (hi Hindi, ta Tamil, es Spanish, fr French, el Greek ...).
`build_videos.py` then makes `training_<video>.mp4` (English) and `training_<video>_<lang>.mp4`; the Training page
shows a language button for each. Captions stay in English (no Telugu font for drawing captions yet).
