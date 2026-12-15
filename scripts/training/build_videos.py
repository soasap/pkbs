# Builds the four PKBS training videos: title card, one captioned still per screen, end card (1280x720, 30 fps).
# D126 languages: English always, plus any voice/<lang>/ folder (out/training_<video>_<lang>.mp4).
# D122 voice: writes narration.json (what is said on each screen). If voice/<video>_<NN>.wav exists (made on the laptop
# by make_training_voice.ps1 with a Windows voice), that screen plays it and lasts as long as the speech + a pause;
# otherwise the screen is silent. Every scene file carries an audio track so they join with -c copy.
# D134/D147 pace: the voice is played slower (TEMPO, default 0.78 = about 22% slower, same pitch) with a longer pause after each
# screen, so people can follow. No new ElevenLabs credits: the same voice files are just stretched here.
import json, os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = json.load(open("scenes.json"))
F = "/usr/share/fonts/truetype/dejavu/"
serif_b = lambda n: ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", n)
sans = lambda n: ImageFont.truetype(F + "DejaVuSans.ttf", n)
sans_b = lambda n: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", n)
MAROON, GOLD, CREAM = (122, 31, 43), (214, 170, 72), (253, 246, 236)
WHO = {"family": "your Matchmaker", "matchmaker": "your State Coordinator", "state": "your Regional Manager", "region": "the Super Admin"}

def card(path, big, small, foot):
    im = Image.new("RGB", (1280, 720), MAROON); d = ImageDraw.Draw(im)
    for y in range(720):                                  # soft vertical shade
        k = y / 720; d.line([(0, y), (1280, y)], fill=(int(122 - 40 * k), int(31 - 12 * k), int(43 - 14 * k)))
    d.rectangle([60, 60, 1220, 660], outline=GOLD, width=3)
    d.text((640, 200), "PKBS", font=serif_b(84), fill=GOLD, anchor="mm")
    d.line([(540, 262), (740, 262)], fill=GOLD, width=2)
    d.text((640, 340), big, font=serif_b(56), fill=CREAM, anchor="mm")
    y = 420
    for line in textwrap.wrap(small, 58):
        d.text((640, y), line, font=sans(28), fill=(240, 222, 200), anchor="mm"); y += 40
    d.text((640, 610), foot, font=sans(20), fill=(220, 190, 150), anchor="mm")
    im.save(path, quality=92)

def scene(src, path, caption, n, total, title):
    im = Image.open(src).convert("RGB")
    band = im.crop((0, 560, 1280, 720)).filter(ImageFilter.GaussianBlur(6))
    im.paste(band, (0, 560))
    ov = Image.new("RGBA", (1280, 720), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 560, 1280, 720], fill=(70, 14, 22, 232))
    d.rectangle([0, 560, 1280, 564], fill=GOLD + (255,))
    im = Image.alpha_composite(im.convert("RGBA"), ov); d = ImageDraw.Draw(im)
    d.text((24, 586), f"{title.replace(' training', '')} · {n} / {total}", font=sans_b(17), fill=GOLD, anchor="lm")
    lines = textwrap.wrap(caption, 62)
    y = 652 - (len(lines) - 1) * 22
    for line in lines:
        d.text((640, y), line, font=sans(32), fill=(255, 255, 255), anchor="mm"); y += 44
    im.convert("RGB").save(path, quality=92)

TEMPO = float(os.environ.get("TEMPO", "0.78"))    # 1.0 = as spoken; smaller = slower (D147: 0.78)
PAUSE = float(os.environ.get("PAUSE", "2.0"))     # seconds of quiet after the speech on each screen


def voice_len(wav):
    if not os.path.exists(wav):
        return 0.0
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def encode(img, out, secs, wav=None):
    """One scene: the still (with fades) plus its voice (slowed by TEMPO), or silence. Lasts max(secs, speech + PAUSE)."""
    speech = voice_len(wav) / TEMPO if wav else 0.0
    secs = round(max(secs, 0.5 + speech + PAUSE), 2)
    tmp = out[:-4] + ".tmp.mp4"
    fo = secs - 0.4
    audio = ["-i", wav] if speech else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    afilter = f"atempo={TEMPO},adelay=500|500,apad,atrim=duration={secs},aresample=44100" if speech else f"atrim=duration={secs}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", img] + audio + ["-vf",
                    f"format=yuv420p,loop=-1:1,trim=duration={secs},fade=t=in:st=0:d=0.4,fade=t=out:st={fo}:d=0.4",
                    "-af", afilter, "-ac", "1", "-c:v", "libx264", "-crf", "26", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "64k", "-t", str(secs), tmp], check=True)
    os.replace(tmp, out)


def narration():
    """What is said on each screen (title, each caption, thank-you). The Windows voice script reads this file."""
    out = []
    for k, v in S.items():
        out.append({"file": f"{k}_00", "text": f"Welcome to P K B S. {v['title']}. {v['sub']}.".replace("PKBS", "P K B S")})
        for i, (u, c) in enumerate(v["scenes"], 1):
            out.append({"file": f"{k}_{i:02d}", "text": v.get("say", {}).get(str(i), c).replace("PKBS", "P K B S")})
        out.append({"file": f"{k}_99", "text": f"Thank you. Read your full manual under Manuals in the left menu. Questions? Ask {WHO[k]}."})
    json.dump(out, open("narration.json", "w"), indent=1, ensure_ascii=False)


narration()

def voice_file(lang, name):
    """D126: the voice for one screen - voice/<lang>/<name>.mp3 (ElevenLabs, Suresh garu's voice); for English the
    older Windows voice voice/<name>.wav is the fallback. None = silent screen."""
    for p in (f"voice/{lang}/{name}.mp3", f"voice/{name}.wav" if lang == "en" else ""):
        if p and os.path.exists(p):
            return p
    return None


def langs():
    """English always; every other language that has voice files in voice/<lang>/."""
    found = [d for d in sorted(os.listdir("voice")) if d != "en" and os.path.isdir(f"voice/{d}")
             and any(f.endswith(".mp3") for f in os.listdir(f"voice/{d}"))] if os.path.isdir("voice") else []
    only = os.environ.get("LANGS")
    return [x for x in ["en"] + found if not only or x in only.split(",")]


os.makedirs("out", exist_ok=True)
for k, v in S.items():                                   # the pictures, once (captions are in English for every language)
    card(f"{k}_intro.jpg", v["title"], v["sub"], "PKBS team training · " + str(len(v["scenes"])) + " screens · about " + str(round((len(v["scenes"]) * 7 + 9) / 60 + 0.4)) + " min")
    for i, (u, c) in enumerate(v["scenes"], 1):
        scene(f"{k}_{i:02d}.jpg", f"{k}_c{i:02d}.jpg", c, i, len(v["scenes"]), v["title"])
    card(f"{k}_end.jpg", "Thank you", "Read your full manual under Manuals in the left menu. Questions? Ask " + WHO[k] + ".", "pkbs.com")
if os.environ.get("ONLY_FRAMES"):
    raise SystemExit
ONLY = [x for x in os.environ.get("KEYS", "").split(",") if x]      # e.g. KEYS=matchmaker,state  (default: all four)
for lang in langs():
    tag = "" if lang == "en" else f"_{lang}"
    for k, v in S.items():
        if ONLY and k not in ONLY:
            continue
        parts = []
        encode(f"{k}_intro.jpg", f"{k}{tag}_s00.mp4", 4, voice_file(lang, f"{k}_00")); parts.append(f"{k}{tag}_s00.mp4")
        for i in range(1, len(v["scenes"]) + 1):
            encode(f"{k}_c{i:02d}.jpg", f"{k}{tag}_s{i:02d}.mp4", 7, voice_file(lang, f"{k}_{i:02d}")); parts.append(f"{k}{tag}_s{i:02d}.mp4")
        encode(f"{k}_end.jpg", f"{k}{tag}_s99.mp4", 5, voice_file(lang, f"{k}_99")); parts.append(f"{k}{tag}_s99.mp4")
        open(f"{k}{tag}_list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{k}{tag}_list.txt", "-c", "copy",
                        "-movflags", "+faststart", f"out/tmp_{k}{tag}.mp4"], check=True)
        os.replace(f"out/tmp_{k}{tag}.mp4", f"out/training_{k}{tag}.mp4")
        print(lang, k, "done")
