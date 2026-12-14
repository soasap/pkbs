# Builds the four PKBS training videos: title card, one captioned still per screen, end card (1280x720, 30 fps).
# D122 voice: writes narration.json (what is said on each screen). If voice/<video>_<NN>.wav exists (made on the laptop
# by make_training_voice.ps1 with a Windows voice), that screen plays it and lasts as long as the speech + a pause;
# otherwise the screen is silent. Every scene file carries an audio track so they join with -c copy.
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

def voice_len(wav):
    if not os.path.exists(wav):
        return 0.0
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def encode(img, out, secs, wav=None):
    """One scene: the still (with fades) plus its voice, or silence. Lasts max(secs, speech + 1.2 s)."""
    speech = voice_len(wav) if wav else 0.0
    secs = round(max(secs, speech + 1.2), 2)
    tmp = out[:-4] + ".tmp.mp4"
    fo = secs - 0.4
    audio = ["-i", wav] if speech else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    afilter = f"adelay=500|500,apad,atrim=duration={secs},aresample=44100" if speech else f"atrim=duration={secs}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", img] + audio + ["-vf",
                    f"format=yuv420p,loop=-1:1,trim=duration={secs},fade=t=in:st=0:d=0.4,fade=t=out:st={fo}:d=0.4",
                    "-af", afilter, "-ac", "1", "-c:v", "libx264", "-crf", "26", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-r", "30", "-c:a", "aac", "-b:a", "64k", "-t", str(secs), tmp], check=True)
    os.replace(tmp, out)


def narration():
    """What is said on each screen (title, each caption, thank-you). The Windows voice script reads this file."""
    out = []
    for k, v in S.items():
        out.append({"file": f"{k}_00", "text": f"Welcome to P K B S. {v['title']}. {v['sub']}."})
        for i, (u, c) in enumerate(v["scenes"], 1):
            out.append({"file": f"{k}_{i:02d}", "text": v.get("say", {}).get(str(i), c).replace("PKBS", "P K B S")})
        out.append({"file": f"{k}_99", "text": f"Thank you. Read your full manual under Manuals in the left menu. Questions? Ask {WHO[k]}."})
    json.dump(out, open("narration.json", "w"), indent=1, ensure_ascii=False)


narration()

os.makedirs("out", exist_ok=True)
for k, v in S.items():
    parts = []
    card(f"{k}_intro.jpg", v["title"], v["sub"], "PKBS team training · " + str(len(v["scenes"])) + " screens · about " + str(round((len(v["scenes"]) * 7 + 9) / 60 + 0.4)) + " min")
    encode(f"{k}_intro.jpg", f"{k}_s00.mp4", 4, f"voice/{k}_00.wav"); parts.append(f"{k}_s00.mp4")
    for i, (u, c) in enumerate(v["scenes"], 1):
        scene(f"{k}_{i:02d}.jpg", f"{k}_c{i:02d}.jpg", c, i, len(v["scenes"]), v["title"])
        if os.environ.get("ONLY_FRAMES"):
            continue
        encode(f"{k}_c{i:02d}.jpg", f"{k}_s{i:02d}.mp4", 7, f"voice/{k}_{i:02d}.wav"); parts.append(f"{k}_s{i:02d}.mp4")
    card(f"{k}_end.jpg", "Thank you", "Read your full manual under Manuals in the left menu. Questions? Ask " + WHO[k] + ".", "pkbs.com · మనసులు కలిసే వేళ" if False else "pkbs.com")
    if os.environ.get("ONLY_FRAMES"):
        continue
    encode(f"{k}_end.jpg", f"{k}_s99.mp4", 5, f"voice/{k}_99.wav"); parts.append(f"{k}_s99.mp4")
    open(f"{k}_list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{k}_list.txt", "-c", "copy",
                    "-movflags", "+faststart", f"out/tmp_{k}.mp4"], check=True)
    os.replace(f"out/tmp_{k}.mp4", f"out/training_{k}.mp4")
    print(k, "done")
