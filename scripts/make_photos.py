"""Orders photo-style pictures for PKBS from an image API (Google Imagen / Gemini, or OpenAI), one per page.

    python scripts/make_photos.py --plan            show the list and the rough cost, spend nothing
    python scripts/make_photos.py                   make every picture that is not made yet
    python scripts/make_photos.py --only family     make (or remake) just one
    python scripts/make_photos.py --force           remake all of them
    python scripts/make_photos.py --from-picture    make the 4 home-page scenes in the STYLE of the
                                                    PKBS theme picture (scripts/reference/pkbs_theme.jpg)
    python scripts/make_photos.py --from-picture --only hero_family --only sambaralu
                                                    remake just those (keeps the ones you like)
    python scripts/make_photos.py --from-picture --only young_couple
                                                    D156: the modern young couple for the home page, top left

Settings in .env (never in Git):
    IMAGE_PROVIDER=google          google or openai
    IMAGE_MODEL=imagen-4.0-generate-001      the model name; change it here when the provider renames models
    IMAGE_REF_MODEL=gemini-2.5-flash-image   Google model that takes our picture as a reference (--from-picture)
    GOOGLE_API_KEY=...             from Google AI Studio (for google)
    OPENAI_API_KEY=...             from platform.openai.com (for openai)

Pictures are saved as app/static/img/photos/<name>.jpg. The site shows a photo when it exists,
and the drawn picture (img/art/<name>.svg) when it does not, so nothing breaks while we wait.
Nothing is ever thrown away: before a picture is replaced, the old one is moved to
image_library/<name>_<date-time>.jpg, so every picture we paid for can be used again elsewhere.
Every person in these pictures is made up by the model: no real people, no logos, no text.
Each run is charged by the image service, so keep the pictures you like and remake only the others.
"""
import base64
import io
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "static" / "img" / "photos"
LIBRARY = ROOT / "image_library"                       # every older version, kept for later use
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

# One style for every picture, so they look like one family (from the PKBS theme picture).
STYLE = ("Photorealistic, warm soft golden light, cream and gold background tones, rich bright silk colours "
         "(maroon, deep green, peacock blue, orange-red, mustard, rani pink, gold), fresh jasmine and marigold "
         "flowers, joyful natural expressions, elegant and dignified, high detail, shallow depth of field. "
         "Made-up people only. No text, no letters, no logos, no watermark.")

# Every person must look like a different individual (the first try copied the same faces everywhere).
DIFFERENT_PEOPLE = ("Every person in the picture must look clearly different from everyone else: different face "
                    "shapes, ages, heights, builds, hairstyles; some men with moustaches or beards, some clean-shaven, "
                    "glasses on some. Every woman wears a different bright silk saree (no two the same colour).")

# ---------- the 12 pictures for the pages (made from words only) ----------
# name: (where it shows on the site, shape, what to show)
PLAN = {
    "hero_couple": ("Home page, top left; Log in page", "3:4",
                    "A young Indian bride and groom in traditional South Indian wedding clothes, she in a maroon "
                    "silk saree with gold jewellery and jasmine in her hair, he in a white silk shirt and veshti "
                    "with a gold-bordered angavastram, smiling at each other, mango-leaf toran above"),
    "hero_family": ("Home page, top right; My page", "3:4",
                    "A happy Indian family at home: a young woman with her father and mother on a wooden swing, "
                    "laughing together, festive silk clothes"),
    "basics": ("Profile step 1: About the person", "3:4",
               "Portrait of a graceful young Indian woman in a maroon silk saree with a gold border, "
               "jasmine in her braided hair, small gold earrings, gentle smile, arched doorway behind"),
    "about": ("Profile step 7: In their own words", "3:4",
              "Portrait of a confident young Indian man in a cream kurta with a gold-bordered angavastram on "
              "one shoulder, warm smile, arched doorway with brass lamps behind"),
    "location": ("Profile step 2: Where they live", "4:3",
                 "A traditional South Indian village house with a red clay tiled roof, white walls, wooden "
                 "pillars on a raised veranda, a colourful kolam rangoli at the doorstep, a tulasi plant in a "
                 "small pillar pot, coconut trees, early morning light"),
    "career": ("Profile step 3: Education and career", "4:3",
               "A young Indian graduate in a cap and gown holding a diploma, standing in a bright university "
               "library with books, a laptop on the desk"),
    "family": ("Profile step 4: Family", "4:3",
               "An Indian family sitting together on a mat in a sunny courtyard, grandparents and parents "
               "talking warmly over cups of tea, a wooden swing behind them"),
    "lifestyle": ("Profile step 5: Lifestyle", "4:3",
                  "A young Indian man and woman trekking on a green mountain trail at sunrise, with backpacks, "
                  "smiling, mountains and pine trees behind"),
    "horoscope": ("Profile step 6: Horoscope", "1:1",
                  "A lit brass diya lamp beside a hand-drawn astrology chart, marigold petals and a brass plate "
                  "on a wooden puja table, close-up"),
    "partner": ("Profile step 8: Partner preferences; Join page", "4:3",
                "An Indian bride and groom exchanging flower garlands under a mandapam decorated with marigolds "
                "and banana leaves, family blessing them"),
    "photos": ("Profile photos page", "1:1",
               "An open family photo album and a camera on a wooden table with jasmine flowers, warm light"),
    "location_city": ("Spare: an American city home for Indian families", "4:3",
                      "A welcoming suburban American house with a small rangoli and marigold garland at the "
                      "front door, a young Indian couple waving, autumn trees"),
}

# ---------- the four home-page corners, in the style of the theme picture ----------
REF_PICTURE = ROOT / "scripts" / "reference" / "pkbs_theme.jpg"
FROM_PICTURE_STYLE = ("Use the reference picture ONLY for its style: South Indian (Telugu) families, warm happy "
                      "smiles, traditional silk clothes, gold jewellery, jasmine, the same rich bright colours, warm "
                      "golden light and soft photo look. Do NOT copy its faces or its layout. New people, a brand new "
                      "scene, no cloud badges, no text.")
FROM_PICTURE = {     # each scene is deliberately different: who, how many, where, light and action
    "hero_couple": ("Home top left: Pellichupulu (the marriage meeting)", "3:4",
                    "Pellichupulu, the first marriage meeting. A close moment with ONLY TWO people in focus: the "
                    "young woman in a silk saree shyly holds out a small brass tray with a cup of filter coffee to "
                    "the young man, who sits on a cane chair and looks up at her with a gentle smile; she looks "
                    "down, smiling shyly. Parents only as a soft blur far behind. Indoors by a window, soft morning "
                    "light. Medium close-up"),
    "hero_family": ("Home top right: Kutumbalu (a young person with their own parents)", "3:4",
                    "Kutumbalu. ONLY THREE people: a young woman sitting between her own father and mother on a "
                    "wooden swing (oonjal) at home, the father with grey hair and glasses, the mother with her arm "
                    "around her daughter, all three laughing together. Traditional home with a carved wooden door, "
                    "kolam on the floor, brass lamp. Warm afternoon light. Medium shot"),
    "bandhutvalu": ("Home bottom left: Bandhutvalu (the two families' parents meet)", "4:3",
                    "Bandhutvalu. ONLY FOUR middle-aged parents, two families becoming relatives: the groom's father "
                    "(tall, bald, white beard, cream kurta) and the bride's father (short, black moustache, glasses, "
                    "white shirt and veshti) hug warmly; the groom's mother (plump, grey bun, mustard-yellow saree) "
                    "and the bride's mother (slim, long braid with jasmine, peacock-blue saree) hold hands and laugh. "
                    "Outdoors in a garden with a jasmine creeper. Late afternoon light. Medium shot"),
    "sambaralu": ("Home bottom right: Sambaralu (celebrating with friends)", "4:3",
                  "Sambaralu, a Holi-style celebration outdoors in bright daylight: the young couple in the centre "
                  "laughing with a big group of their young friends, everyone throwing clouds of bright coloured "
                  "powder (pink, yellow, green, orange, blue), faces and white clothes splashed with colour, some "
                  "dancing with arms in the air, pure joy and energy. Wide shot, very colourful"),
}

# D156: modern young couple for the home page top left (young members said the site looked too traditional).
# Same warm light and colours as the theme picture, but today's clothes and a casual first meeting.
FROM_PICTURE["young_couple"] = (
    "Home top left: modern Pellichupulu (a young couple's first meeting)", "3:4",
    "A modern first meeting. ONLY TWO people: a Telugu-American young woman and young man in their late twenties "
    "sitting across a small table at a bright, stylish cafe, laughing naturally together, two cups of filter coffee "
    "between them. She wears a modern mustard-yellow kurta top with jeans, small gold jhumka earrings and a few "
    "jasmine flowers in her open hair; he wears a smart navy shirt with rolled sleeves and a watch. A marigold "
    "garland on the wall behind. Warm morning light through a big window. Medium close-up")
MODERN = {"young_couple"}       # these skip the silk-saree style lines
MODERN_STYLE = ("Photorealistic, warm soft golden light, cream and gold tones with touches of marigold and maroon, "
                "joyful natural expressions, high detail, shallow depth of field. Made-up people only. "
                "No text, no letters, no logos, no watermark.")

COST_EACH = {"google": 0.04, "openai": 0.20}           # rough US$ per picture, December 2026


def ask_google(model, prompt, shape):
    key = os.getenv("GOOGLE_API_KEY") or sys.exit("Put GOOGLE_API_KEY in .env first.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict"
    body = {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": shape}}
    data = _post(url, body, {"x-goog-api-key": key})
    return base64.b64decode(data["predictions"][0]["bytesBase64Encoded"])


def ask_openai(model, prompt, shape):
    key = os.getenv("OPENAI_API_KEY") or sys.exit("Put OPENAI_API_KEY in .env first.")
    size = {"3:4": "1024x1536", "4:3": "1536x1024", "1:1": "1024x1024"}[shape]
    body = {"model": model, "prompt": prompt, "size": size, "n": 1}
    data = _post("https://api.openai.com/v1/images/generations", body, {"Authorization": f"Bearer {key}"})
    return base64.b64decode(data["data"][0]["b64_json"])


def ask_google_with_picture(model, prompt, shape):
    """Gemini image model: our theme picture goes in with the words, a new picture comes back."""
    key = os.getenv("GOOGLE_API_KEY") or sys.exit("Put GOOGLE_API_KEY in .env first.")
    picture = base64.b64encode(REF_PICTURE.read_bytes()).decode()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": picture}}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": shape}}}
    data = _post(url, body, {"x-goog-api-key": key})
    for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
        blob = part.get("inlineData") or part.get("inline_data")
        if blob:
            return base64.b64decode(blob["data"])
    sys.exit(f"No picture came back. The service said: {json.dumps(data)[:400]}")


def _post(url, body, headers):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"The image service said no ({e.code}): {e.read().decode()[:400]}\n"
                 "If it mentions the model, check the current model name and put it in IMAGE_MODEL in .env.")


def keep_old(path: Path):
    """Move the picture we are about to replace into image_library/, with the date and time in its name."""
    if path.exists():
        LIBRARY.mkdir(exist_ok=True)
        stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d_%H%M%S")
        target, n = LIBRARY / f"{path.stem}_{stamp}{path.suffix}", 1
        while target.exists():                                  # never overwrite a kept picture
            n += 1
            target = LIBRARY / f"{path.stem}_{stamp}_{n}{path.suffix}"
        shutil.move(str(path), str(target))


def save(raw: bytes, path: Path):
    from PIL import Image
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img.thumbnail((1600, 1600))
    keep_old(path)
    img.save(path, "JPEG", quality=86, optimize=True, progressive=True)


def chosen(names_allowed):
    """Names given with --only (may repeat). Stops with a clear message on a wrong name."""
    only = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--only"]
    for n in only:
        if n not in names_allowed:
            sys.exit(f"Unknown picture {n}. Choose from: {', '.join(names_allowed)}")
    return only


def main_from_picture():
    model = os.getenv("IMAGE_REF_MODEL", "gemini-2.5-flash-image")
    names = chosen(FROM_PICTURE) or list(FROM_PICTURE)
    print(f"Style from {REF_PICTURE.name} · model: {model}")
    for n in names:
        where, shape, _ = FROM_PICTURE[n]
        print(f"  {n:15} {shape:4}  {where}")
    print(f"Rough cost: {len(names)} pictures × $0.04 ≈ ${len(names) * 0.04:.2f}")
    if "--plan" in sys.argv:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        where, shape, what = FROM_PICTURE[n]
        print(f"Making {n} ...", flush=True)
        prompt = f"{what}. {MODERN_STYLE}" if n in MODERN else f"{what}. {FROM_PICTURE_STYLE} {DIFFERENT_PEOPLE} {STYLE}"
        save(ask_google_with_picture(model, prompt, shape), OUT / f"{n}.jpg")
    print(f"Done. Saved in {OUT}. Older versions are in {LIBRARY}. Restart the site to see them.")


def main():
    if "--from-picture" in sys.argv:
        return main_from_picture()
    provider = os.getenv("IMAGE_PROVIDER", "google").lower()
    model = os.getenv("IMAGE_MODEL") or ("imagen-4.0-generate-001" if provider == "google" else "gpt-image-2")
    only = chosen(PLAN)
    names = only or list(PLAN)
    todo = [n for n in names if "--force" in sys.argv or only or not (OUT / f"{n}.jpg").exists()]

    print(f"Provider: {provider} · model: {model}")
    for n in names:
        where, shape, _ = PLAN[n]
        mark = "to make" if n in todo else "already made"
        print(f"  {n:15} {shape:4}  {where}  [{mark}]")
    each = COST_EACH.get(provider, 0.2)
    print(f"Rough cost: {len(todo)} pictures × ${each:.2f} ≈ ${len(todo) * each:.2f}")
    if "--plan" in sys.argv or not todo:
        return

    OUT.mkdir(parents=True, exist_ok=True)
    ask = ask_google if provider == "google" else ask_openai
    for n in todo:
        where, shape, what = PLAN[n]
        print(f"Making {n} ...", flush=True)
        people = f" {DIFFERENT_PEOPLE}" if n in ("hero_family", "family", "partner", "lifestyle") else ""
        save(ask(model, f"{what}.{people} {STYLE}", shape), OUT / f"{n}.jpg")
    print(f"Done. Saved in {OUT}. Older versions are in {LIBRARY}. Restart the site to see them.")


if __name__ == "__main__":
    main()
