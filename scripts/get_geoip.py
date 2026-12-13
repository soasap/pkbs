"""Downloads MaxMind's free GeoLite2-City file to data/GeoLite2-City.mmdb (for the "where people log in from" map).

Runs on Render during every build (Build Command: pip install -r requirements.txt && python scripts/get_geoip.py),
so the live site always has a fresh copy. The file is 50 MB and stays out of Git.

Settings (Render Environment, never in Git): MAXMIND_LICENSE_KEY, and MAXMIND_ACCOUNT_ID (numbers only)
(maxmind.com > My account > Manage license keys). It tries MaxMind's new download address first, then the
older one that needs only the key. If both fail, the build still goes on; the map just stays empty.
MaxMind's own error message is printed (with the key hidden) so the reason is clear in the build log.

    python scripts/get_geoip.py
"""
import base64
import io
import os
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

NEW_URL = "https://download.maxmind.com/geoip/databases/GeoLite2-City/download?suffix=tar.gz"
OLD_URL = "https://download.maxmind.com/app/geoip_download?edition_id=GeoLite2-City&suffix=tar.gz&license_key="
TARGET = Path(__file__).resolve().parent.parent / "data" / "GeoLite2-City.mmdb"


class _NoAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """MaxMind sends the file from a storage link that has its own signature; our login must not go along."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def _fetch(url: str, headers: dict) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "pkbs-build", **headers})
    with urllib.request.build_opener(_NoAuthOnRedirect).open(req, timeout=120) as r:
        return r.read()


def _why(e: urllib.error.HTTPError, key: str) -> str:
    """MaxMind's short reason, with the key blanked out."""
    try:
        body = e.read(300).decode("utf-8", "replace").strip().replace("\n", " ")
    except Exception:
        body = ""
    return f"HTTP {e.code} {body}".replace(key, "***")[:300]


def main() -> int:
    account = os.getenv("MAXMIND_ACCOUNT_ID", "").strip()
    key = os.getenv("MAXMIND_LICENSE_KEY", "").strip()
    if not key:
        print("GeoLite2: MAXMIND_LICENSE_KEY not set, skipping (map stays empty).")
        return 0
    if account and not account.isdigit():
        print("GeoLite2: MAXMIND_ACCOUNT_ID should be numbers only (from maxmind.com > My account).")
    tries = []
    if account.isdigit():
        auth = base64.b64encode(f"{account}:{key}".encode()).decode()
        tries.append(("new address", NEW_URL, {"Authorization": f"Basic {auth}"}))
    tries.append(("old address", OLD_URL + urllib.parse.quote(key), {}))
    for name, url, headers in tries:
        try:
            data = _fetch(url, headers)
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
                member = next(m for m in tar.getmembers() if m.name.endswith("GeoLite2-City.mmdb"))
                TARGET.parent.mkdir(exist_ok=True)
                TARGET.write_bytes(tar.extractfile(member).read())
            print(f"GeoLite2: saved {TARGET} ({TARGET.stat().st_size // 1_000_000} MB) from the {name}.")
            return 0
        except urllib.error.HTTPError as e:
            print(f"GeoLite2: {name} refused: {_why(e, key)}")
        except Exception as e:                   # never break the build over the map
            print(f"GeoLite2: {name} failed ({type(e).__name__}).")
    print("GeoLite2: download failed. Map stays empty until the next build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
