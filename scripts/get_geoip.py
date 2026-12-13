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
    except Exception as e:                       # never break the build over the map
        print(f"GeoLite2: download failed ({type(e).__name__}), map stays empty until the next build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
