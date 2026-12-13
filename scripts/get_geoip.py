"""Downloads MaxMind's free GeoLite2-City file to data/GeoLite2-City.mmdb (for the "where people log in from" map).

Runs on Render during every build (Build Command: pip install -r requirements.txt && python scripts/get_geoip.py),
so the live site always has a fresh copy. The file is 50 MB and stays out of Git.

Settings (Render Environment, never in Git): MAXMIND_ACCOUNT_ID, MAXMIND_LICENSE_KEY
(maxmind.com > My account > Manage license keys). If they are missing or the download fails, the build still
goes on; the map just stays empty until the next build.

    python scripts/get_geoip.py
"""
import base64
import io
import os
import sys
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://download.maxmind.com/geoip/databases/GeoLite2-City/download?suffix=tar.gz"
TARGET = Path(__file__).resolve().parent.parent / "data" / "GeoLite2-City.mmdb"


def main() -> int:
    account, key = os.getenv("MAXMIND_ACCOUNT_ID", "").strip(), os.getenv("MAXMIND_LICENSE_KEY", "").strip()
    if not account or not key:
        print("GeoLite2: MAXMIND_ACCOUNT_ID / MAXMIND_LICENSE_KEY not set, skipping (map stays empty).")
        return 0
    try:
        auth = base64.b64encode(f"{account}:{key}".encode()).decode()
        req = urllib.request.Request(URL, headers={"Authorization": f"Basic {auth}", "User-Agent": "pkbs-build"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            member = next(m for m in tar.getmembers() if m.name.endswith("GeoLite2-City.mmdb"))
            TARGET.parent.mkdir(exist_ok=True)
            TARGET.write_bytes(tar.extractfile(member).read())
        print(f"GeoLite2: saved {TARGET} ({TARGET.stat().st_size // 1_000_000} MB).")
    except urllib.error.HTTPError as e:          # never break the build over the map
        hint = {401: "Account ID or license key is wrong, or the new key is not active yet (wait a few minutes)",
                403: "this account is not allowed to download GeoLite2 (accept the GeoLite2 licence on maxmind.com)",
                429: "too many downloads today, try again tomorrow"}.get(e.code, "MaxMind refused the download")
        print(f"GeoLite2: download failed, HTTP {e.code}: {hint}. Map stays empty until the next build.")
    except Exception as e:
        print(f"GeoLite2: download failed ({type(e).__name__}), map stays empty until the next build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
