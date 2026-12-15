# D126: speaks the training-video narration in Suresh garu's own cloned voice (ElevenLabs), in any language.
#
# Run on the laptop, from the pkbs folder:
#     python scripts/training/make_voice_elevenlabs.py            (English and Telugu)
#     python scripts/training/make_voice_elevenlabs.py --lang te  (one language)
#     python scripts/training/make_voice_elevenlabs.py --dir scripts/business_video   (the business video, D148)
#
# Needs two lines in .env (never in git, never in chat):  ELEVENLABS_API_KEY=...   ELEVENLABS_VOICE_ID=...
# Words: narration.json (English) and narration_<lang>.json (te = Telugu; add hi, ta, es ... the same way).
# Writes voice/<lang>/<screen>.mp3. Only screens whose words changed are spoken again (voice/<lang>/.hashes.json),
# so a rebuild after small page changes uses very few credits. Then build_videos.py makes the videos.
import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
# English sounds best on multilingual v2; Telugu, Tamil and most other languages need eleven_v3.
MODELS = {"en": "eleven_multilingual_v2"}
DEFAULT_MODEL = "eleven_v3"


def load_env():
    """Read KEY=value lines from .env (values are never printed)."""
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def languages():
    """en (narration.json) plus every narration_<lang>.json next to this script."""
    out = ["en"]
    for f in sorted(os.listdir(HERE)):
        if f.startswith("narration_") and f.endswith(".json"):
            out.append(f[len("narration_"):-len(".json")])
    return out


def speak(text, lang, key, voice):
    model = os.getenv("ELEVENLABS_MODEL_" + lang.upper()) or MODELS.get(lang, DEFAULT_MODEL)
    body = json.dumps({"text": text, "model_id": model,
                       "voice_settings": {"stability": 0.5, "similarity_boost": 0.85}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                                 data=body, headers={"xi-api-key": key, "Content-Type": "application/json",
                                                     "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", help="one language code, e.g. en or te (default: all)")
    ap.add_argument("--force", action="store_true", help="speak every screen again")
    ap.add_argument("--dir", help="folder with narration*.json (default: this training folder)")
    a = ap.parse_args()
    global HERE
    if a.dir:
        HERE = os.path.abspath(a.dir)
    load_env()
    key, voice = os.getenv("ELEVENLABS_API_KEY"), os.getenv("ELEVENLABS_VOICE_ID")
    if not key or not voice:
        sys.exit("Put ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in .env first.")
    for lang in [a.lang] if a.lang else languages():
        src = os.path.join(HERE, "narration.json" if lang == "en" else f"narration_{lang}.json")
        if not os.path.exists(src):
            print(f"{lang}: no words file ({os.path.basename(src)}) - skipped")
            continue
        items = json.load(open(src, encoding="utf-8"))
        out = os.path.join(HERE, "voice", lang)
        os.makedirs(out, exist_ok=True)
        hashes_path = os.path.join(out, ".hashes.json")
        hashes = json.load(open(hashes_path)) if os.path.exists(hashes_path) else {}
        made = chars = 0
        for it in items:
            h = hashlib.sha1(it["text"].encode("utf-8")).hexdigest()
            mp3 = os.path.join(out, it["file"] + ".mp3")
            if not a.force and hashes.get(it["file"]) == h and os.path.exists(mp3):
                continue
            try:
                audio = speak(it["text"], lang, key, voice)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:300]
                sys.exit(f"{lang} {it['file']}: ElevenLabs said {e.code}: {detail}")
            with open(mp3, "wb") as f:
                f.write(audio)
            hashes[it["file"]] = h
            json.dump(hashes, open(hashes_path, "w"), indent=1)
            made += 1
            chars += len(it["text"])
            print(f"{lang} {it['file']} done")
        print(f"{lang}: {made} new voice files ({chars} characters of credit used); {len(items) - made} unchanged.")


if __name__ == "__main__":
    main()
