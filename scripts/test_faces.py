"""Drawn (cartoon) portraits for TEST profiles only (D98). No real person, no photo: simple shapes in many skin tones,
hair styles, clothes and backgrounds, so the test site looks lived-in. Used by scripts/load_test_data.py.

    python scripts/test_faces.py          writes a preview sheet: manuals/screens/test_faces_preview.png
"""
import io
import random

from PIL import Image, ImageDraw, ImageFilter

SKIN = ["#f1c9a5", "#e5b48f", "#d9a27a", "#c98d63", "#b97a52", "#a86b45", "#8d5a3b", "#7a4b30"]
HAIR = ["#1b1210", "#2b1b14", "#3a2618", "#4a3020", "#20140e", "#5a3a22"]
CLOTH = ["#8a1538", "#c9a227", "#2f7a3a", "#1f5f8b", "#6a2d8f", "#d2622a", "#0f766e", "#b0303f", "#334155", "#be185d"]
BACK = [("#fde7c8", "#f7c98b"), ("#e0f2fe", "#bae6fd"), ("#fce7f3", "#f9a8d4"), ("#ecfccb", "#bef264"),
        ("#ede9fe", "#c4b5fd"), ("#fff7ed", "#fdba74"), ("#f1f5f9", "#cbd5e1"), ("#fef9c3", "#fde047")]


def _gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    t, b = Image.new("RGB", (1, 1), top).getpixel((0, 0)), Image.new("RGB", (1, 1), bottom).getpixel((0, 0))
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(t[i] + (b[i] - t[i]) * k) for i in range(3)))
    return img


def portrait(woman: bool, seed: int, size=(480, 600)) -> Image.Image:
    r = random.Random(seed)
    w, h = size
    img = _gradient(w, h, *r.choice(BACK))
    d = ImageDraw.Draw(img)
    skin, hair, cloth = r.choice(SKIN), r.choice(HAIR), r.choice(CLOTH)
    cx, cy = w // 2, int(h * 0.42)
    fw, fh = int(w * r.uniform(0.27, 0.31)), int(h * r.uniform(0.25, 0.28))
    # long hair behind the head
    if woman and r.random() < 0.8:
        d.rounded_rectangle([cx - fw * 0.95, cy - fh * 0.6, cx + fw * 0.95, cy + fh * r.uniform(1.0, 1.6)], radius=60, fill=hair)
    # shoulders and clothes
    d.ellipse([cx - w * 0.48, h * 0.70, cx + w * 0.48, h * 1.25], fill=cloth)
    if woman and r.random() < 0.6:                         # saree pallu
        d.polygon([(cx - w * 0.30, h * 0.74), (cx + w * 0.10, h * 1.0), (cx - w * 0.05, h * 1.0)], fill=r.choice(CLOTH))
    elif not woman and r.random() < 0.5:                   # collar
        d.polygon([(cx - 40, h * 0.71), (cx, h * 0.80), (cx + 40, h * 0.71)], fill="#f8fafc")
    d.rectangle([cx - fw * 0.28, cy + fh * 0.6, cx + fw * 0.28, h * 0.74], fill=skin)            # neck
    d.ellipse([cx - fw, cy - fh, cx + fw, cy + fh], fill=skin)                                     # face
    d.ellipse([cx - fw * 1.1, cy - fh * 0.15, cx - fw * 0.88, cy + fh * 0.25], fill=skin)         # ears
    d.ellipse([cx + fw * 0.88, cy - fh * 0.15, cx + fw * 1.1, cy + fh * 0.25], fill=skin)
    # hair on top
    style = r.randint(0, 3)
    if woman:
        d.pieslice([cx - fw * 1.05, cy - fh * 1.15, cx + fw * 1.05, cy + fh * 0.5], 180, 360, fill=hair)
        if style == 0:
            d.ellipse([cx - fw * 0.45, cy - fh * 1.45, cx + fw * 0.45, cy - fh * 0.85], fill=hair)      # bun
        d.polygon([(cx - fw * 0.1, cy - fh * 0.95), (cx + fw * 0.9, cy - fh * 0.2), (cx + fw, cy - fh * 0.6)], fill=hair)
    else:
        top = cy - fh * (1.12 if style else 1.02)
        d.pieslice([cx - fw * 1.02, top, cx + fw * 1.02, cy + fh * 0.35], 180, 360, fill=hair)
        if style == 2:
            d.rectangle([cx - fw * 0.95, cy - fh * 0.55, cx - fw * 0.75, cy - fh * 0.05], fill=hair)
            d.rectangle([cx + fw * 0.75, cy - fh * 0.55, cx + fw * 0.95, cy - fh * 0.05], fill=hair)
    # eyes, brows, nose, mouth
    ey = cy - fh * 0.05
    for sx in (-1, 1):
        ex = cx + sx * fw * 0.4
        d.ellipse([ex - 13, ey - 8, ex + 13, ey + 8], fill="#ffffff")
        d.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill="#2b1a10")
        d.line([ex - 16, ey - 20 - r.randint(0, 4), ex + 14, ey - 22], fill=hair, width=5)
    d.line([cx, ey + 10, cx - 6, cy + fh * 0.32, cx + 4, cy + fh * 0.34], fill="#8a5a3c", width=3)
    smile = r.randint(0, 2)
    my = cy + fh * 0.55
    d.arc([cx - 30, my - 18 - smile * 4, cx + 30, my + 12], 15, 165, fill="#9b2c3c", width=5)
    if woman:
        if r.random() < 0.6:
            d.ellipse([cx - 5, ey - 34, cx + 5, ey - 24], fill="#b91c1c")                      # bindi
        if r.random() < 0.7:
            for sx in (-1, 1):
                d.ellipse([cx + sx * fw * 1.0 - 6, cy + fh * 0.28, cx + sx * fw * 1.0 + 6, cy + fh * 0.4], fill="#eab308")
    else:
        if r.random() < 0.45:
            d.chord([cx - 34, my - 26, cx + 34, my - 2], 180, 360, fill=hair)                   # moustache
        if r.random() < 0.25:
            d.chord([cx - fw * 0.85, cy + fh * 0.2, cx + fw * 0.85, cy + fh * 1.05], 0, 180, fill=hair)  # beard
            d.arc([cx - 30, my - 18, cx + 30, my + 12], 15, 165, fill="#9b2c3c", width=5)
        if r.random() < 0.2:
            for sx in (-1, 1):                                                                  # glasses
                ex = cx + sx * fw * 0.4
                d.ellipse([ex - 24, ey - 18, ex + 24, ey + 18], outline="#1f2937", width=4)
            d.line([cx - fw * 0.4 + 24, ey, cx + fw * 0.4 - 24, ey], fill="#1f2937", width=4)
    return img.filter(ImageFilter.SMOOTH)


def parents(seed: int, size=(480, 600)) -> Image.Image:
    """Two older figures side by side (for the optional parents' photo)."""
    r = random.Random(seed)
    img = _gradient(*size, *r.choice(BACK))
    for k, woman in ((0, False), (1, True)):
        face = portrait(woman, seed * 7 + k, (240, 300)).crop((10, 30, 230, 300))
        img.paste(face.resize((236, 290)), (4 + k * 240, 160))
    return img


def jpeg(img: Image.Image, size, quality=78) -> bytes:
    im = img.copy()
    im.thumbnail(size)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


def pool(n_each: int = 80):
    """{'woman': [(full, thumb)...], 'man': [...], 'parents': [...]} ready to insert."""
    out = {"woman": [], "man": [], "parents": []}
    for i in range(n_each):
        for key, woman in (("woman", True), ("man", False)):
            im = portrait(woman, i * 2 + (1 if woman else 0))
            out[key].append((jpeg(im, (360, 450), 70), jpeg(im, (200, 250), 70)))
    for i in range(max(10, n_each // 4)):
        im = parents(1000 + i)
        out["parents"].append((jpeg(im, (360, 450), 70), jpeg(im, (200, 250), 70)))
    return out


if __name__ == "__main__":
    from pathlib import Path
    sheet = Image.new("RGB", (8 * 160, 3 * 200), "white")
    for i in range(24):
        im = portrait(i % 2 == 0, i) if i < 20 else parents(1000 + i)
        sheet.paste(im.resize((160, 200)), ((i % 8) * 160, (i // 8) * 200))
    p = Path(__file__).resolve().parent.parent / "manuals" / "screens" / "test_faces_preview.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(p)
    print("wrote", p)
