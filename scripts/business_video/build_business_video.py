# D148: "How PKBS runs as a business" - one video for the owner and the team (1280x720, 30 fps).
#
# Words and slides: slides.json (title, points, what is said in English "en" and Telugu "te").
# Run from this folder:   python build_business_video.py
#   1. writes narration.json (English) and narration_te.json (Telugu) for the voice
#   2. draws one picture per slide (slide_NN.jpg)
#   3. makes out/PKBS_How_We_Run.mp4 and, when Telugu voice files exist, out/PKBS_How_We_Run_te.mp4
# Voice (optional, Suresh garu's ElevenLabs voice, laptop only):
#   python scripts/training/make_voice_elevenlabs.py --dir scripts/business_video
#   -> voice/en/biz_NN.mp3 and voice/te/biz_NN.mp3, then run this script again.
# Without voice files the video is silent and each slide stays long enough to read.
# The voice is played a little slower (TEMPO 0.78, same pitch) with 2 seconds of quiet after each slide.
import json
import os
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
SLIDES = json.load(open("slides.json", encoding="utf-8"))
F = "/usr/share/fonts/truetype/dejavu/"
if not os.path.exists(F + "DejaVuSans.ttf"):                       # Windows laptop
    F = "C:/Windows/Fonts/"
    serif_b = lambda n: ImageFont.truetype(F + "georgiab.ttf", n)
    sans = lambda n: ImageFont.truetype(F + "segoeui.ttf", n)
    sans_b = lambda n: ImageFont.truetype(F + "segoeuib.ttf", n)
else:
    serif_b = lambda n: ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", n)
    sans = lambda n: ImageFont.truetype(F + "DejaVuSans.ttf", n)
    sans_b = lambda n: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", n)
MAROON, GOLD, CREAM, INK, RED = (122, 31, 43), (214, 170, 72), (253, 246, 236), (43, 33, 24), (163, 39, 31)
TEMPO = float(os.environ.get("TEMPO", "0.78"))
PAUSE = float(os.environ.get("PAUSE", "2.0"))
SOURCES = ("Sources: Trade Brains on Matrimony.com results (Aug 2026); StartupTalky Shaadi.com case study; "
           "Redseer market study (Dec 2025); California Civil Code 1694.1.")


def narration():
    """narration.json / narration_te.json: one line per slide, read by make_voice_elevenlabs.py."""
    for lang, name in (("en", "narration.json"), ("te", "narration_te.json")):
        json.dump([{"file": f"biz_{i:02d}", "text": s[lang]} for i, s in enumerate(SLIDES, 1)],
                  open(name, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def draw(i, s, path):
    """A cream slide with a maroon title band, gold rule, numbered points and the PKBS footer."""
    im = Image.new("RGB", (1280, 720), CREAM)
    d = ImageDraw.Draw(im)
    first, last = i == 1, i == len(SLIDES)
    if first or last:                                   # title and closing slides: full maroon
        for y in range(720):
            k = y / 720
            d.line([(0, y), (1280, y)], fill=(int(122 - 40 * k), int(31 - 12 * k), int(43 - 14 * k)))
        d.rectangle([50, 50, 1230, 670], outline=GOLD, width=3)
        d.text((640, 170), "PKBS", font=serif_b(80), fill=GOLD, anchor="mm")
        d.line([(540, 228), (740, 228)], fill=GOLD, width=2)
        d.text((640, 320), s["title"], font=serif_b(54), fill=CREAM, anchor="mm")
        y = 410
        for p in s["points"]:
            for line in textwrap.wrap(p, 60):
                d.text((640, y), line, font=sans(28), fill=(240, 222, 200), anchor="mm")
                y += 42
            y += 10
        d.text((640, 630), "Operating playbook · December 2026", font=sans(20), fill=(220, 190, 150), anchor="mm")
        im.save(path, quality=92)
        return
    d.rectangle([0, 0, 1280, 112], fill=MAROON)
    d.rectangle([0, 112, 1280, 117], fill=GOLD)
    d.text((56, 58), s["title"], font=serif_b(42), fill=CREAM, anchor="lm")
    d.text((1224, 58), f"{i} / {len(SLIDES)}", font=sans_b(20), fill=GOLD, anchor="rm")
    y = 160
    pts = s["points"]
    size = 27 if sum(len(p) for p in pts) < 380 else 24
    wrap = 72 if size == 27 else 80
    for n, p in enumerate(pts, 1):
        lines = textwrap.wrap(p, wrap)
        h = len(lines) * (size + 12) + 18
        d.rounded_rectangle([56, y, 1224, y + h], radius=14, fill=(255, 251, 242), outline=(236, 213, 163), width=2)
        d.ellipse([72, y + h / 2 - 17, 106, y + h / 2 + 17], fill=RED)
        d.text((89, y + h / 2), str(n), font=sans_b(18), fill=(255, 255, 255), anchor="mm")
        ty = y + 12
        for line in lines:
            d.text((126, ty), line, font=sans(size), fill=INK)
            ty += size + 12
        y += h + 14
    d.line([(56, 664), (1224, 664)], fill=(236, 213, 163), width=1)
    foot = SOURCES if i == 2 else "PKBS · How we run the business"
    d.text((640, 688), foot, font=sans(15 if i == 2 else 17), fill=(140, 110, 80), anchor="mm")
    im.save(path, quality=92)


def seconds_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def encode(img, out, text, voice):
    """One slide: the picture with fades, plus its voice (slowed) or silence long enough to read the slide."""
    speech = seconds_of(voice) / TEMPO if voice else 0.0
    read = 5 + len(text.split()) / 3.0                  # silent: time to read the points on the slide
    secs = round(0.5 + speech + PAUSE if speech else read, 2)
    tmp = out[:-4] + ".tmp.mp4"
    audio = ["-i", voice] if speech else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    af = f"atempo={TEMPO},adelay=500|500,apad,atrim=duration={secs},aresample=44100" if speech else f"atrim=duration={secs}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", img] + audio + [
        "-vf", f"format=yuv420p,loop=-1:1,trim=duration={secs},fade=t=in:st=0:d=0.4,fade=t=out:st={secs - 0.4}:d=0.4",
        "-af", af, "-ac", "1", "-c:v", "libx264", "-crf", "24", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-r", "30", "-c:a", "aac", "-b:a", "64k", "-t", str(secs), tmp], check=True)
    os.replace(tmp, out)


def build(lang):
    tag = "" if lang == "en" else f"_{lang}"
    parts = []
    for i, s in enumerate(SLIDES, 1):
        v = f"voice/{lang}/biz_{i:02d}.mp3"
        part = f"part{tag}_{i:02d}.mp4"
        encode(f"slide_{i:02d}.jpg", part, s["title"] + " " + " ".join(s["points"]), v if os.path.exists(v) else None)
        parts.append(part)
    open(f"list{tag}.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    os.makedirs("out", exist_ok=True)
    final = f"out/PKBS_How_We_Run{tag}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"list{tag}.txt",
                    "-c", "copy", "-movflags", "+faststart", final + ".tmp.mp4"], check=True)
    os.replace(final + ".tmp.mp4", final)
    print(f"{final}  ({seconds_of(final) / 60:.1f} min)")


if __name__ == "__main__":
    narration()
    for i, s in enumerate(SLIDES, 1):
        draw(i, s, f"slide_{i:02d}.jpg")
    build("en")
    if os.path.isdir("voice/te") and any(f.endswith(".mp3") for f in os.listdir("voice/te")):
        build("te")
