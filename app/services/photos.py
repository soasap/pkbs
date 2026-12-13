"""Profile photos: checked, shrunk, cleaned and stored privately in the database.

- Only real images are accepted (JPEG, PNG, WebP, HEIC is not supported by browsers so it is refused).
- Each photo is re-saved as a fresh JPEG. That removes hidden data such as the GPS location of the
  phone that took it, which would otherwise show where a member lives.
- Photos are never public files: /photo/<id> checks who is asking before sending it.
"""
import io

from PIL import Image, ImageOps

from app import db

MAX_PHOTOS = 6
FULL_SIZE = 1200
THUMB_SIZE = 360


class PhotoError(ValueError):
    pass


def _to_jpeg(img, size, quality):
    img = img.copy()
    img.thumbnail((size, size))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
    return out.getvalue()


def process(raw: bytes) -> tuple[bytes, bytes]:
    """Returns (full, thumbnail) JPEG bytes, or raises PhotoError."""
    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
        img = Image.open(io.BytesIO(raw))
    except Exception:
        raise PhotoError("That file is not a photo we can read. Please use a JPEG or PNG.")
    if img.format not in ("JPEG", "PNG", "WEBP", "MPO"):
        raise PhotoError("Please use a JPEG, PNG or WebP photo.")
    if min(img.size) < 200:
        raise PhotoError("That photo is very small. Please use one at least 200 pixels wide.")
    img = ImageOps.exif_transpose(img).convert("RGB")   # keep it upright, drop hidden data
    return _to_jpeg(img, FULL_SIZE, 82), _to_jpeg(img, THUMB_SIZE, 78)


MAX_PARENT_PHOTOS = 2      # D94: optional photos of the parents, shown only after both families accept


def add(user_id: int, raw: bytes, kind: str = "self") -> int:
    kind = "parents" if kind == "parents" else "self"
    same = "kind = 'parents'" if kind == "parents" else "(kind IS NULL OR kind = 'self')"
    count = db.scalar(f"SELECT COUNT(*) AS n FROM pk_photos WHERE user_id = ? AND {same}", (user_id,)) or 0
    limit = MAX_PARENT_PHOTOS if kind == "parents" else MAX_PHOTOS
    if count >= limit:
        raise PhotoError(f"You can have up to {limit} {'parents’ ' if kind == 'parents' else ''}photos. Please delete one first.")
    full, thumb = process(raw)
    is_main = 1 if count == 0 and kind == "self" else 0
    return db.execute("INSERT INTO pk_photos (user_id, data, thumb, status, is_main, created_at, kind) "
                      "VALUES (?, ?, ?, 'pending', ?, ?, ?)", (user_id, full, thumb, is_main, db.now(), kind))


def list_for(user_id: int, approved_only: bool, kind: str = "self"):
    q = "SELECT id, status, is_main FROM pk_photos WHERE user_id = ? AND " + \
        ("kind = 'parents'" if kind == "parents" else "(kind IS NULL OR kind = 'self')")
    if approved_only:
        q += " AND status = 'approved'"
    return db.query(q + " ORDER BY is_main DESC, id", (user_id,))
