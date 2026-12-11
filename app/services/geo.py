"""Where people join and log in from (city, state, country), like Natle's visitor map.

The internet address is looked up in MaxMind's free GeoLite2-City file (GEOIP_DB_PATH, default
data/GeoLite2-City.mmdb; the file is kept out of Git). Only a salted hash of the address is stored, never
the address itself. If the file or the geoip2 package is missing, the place is simply left empty, and a
lookup problem never stops anyone from logging in.
"""
import hashlib
import ipaddress
import os
from functools import lru_cache

from flask import current_app

from app import db
from app.services.security import client_ip

GEO_DB_PATH = os.getenv("GEOIP_DB_PATH", "data/GeoLite2-City.mmdb")


@lru_cache(maxsize=1)
def _reader():
    try:
        import geoip2.database
        if os.path.exists(GEO_DB_PATH):
            return geoip2.database.Reader(GEO_DB_PATH)
    except Exception:
        pass
    return None


def lookup(ip: str) -> dict:
    out = {"country": None, "country_code": None, "region": None, "city": None, "latitude": None, "longitude": None}
    try:
        if not ip or not ipaddress.ip_address(ip).is_global:
            return out
    except ValueError:
        return out
    reader = _reader()
    if reader is None:
        return out
    try:
        r = reader.city(ip)
        out.update(country=r.country.name, country_code=r.country.iso_code, region=r.subdivisions.most_specific.name,
                   city=r.city.name,
                   latitude=round(r.location.latitude, 2) if r.location.latitude is not None else None,
                   longitude=round(r.location.longitude, 2) if r.location.longitude is not None else None)
    except Exception:
        pass
    return out


def record(user_id: int, event_type: str) -> None:
    """event_type 'login' or 'signup'. Never breaks the request."""
    try:
        ip = client_ip()
        g = lookup(ip)
        salt = current_app.config.get("SECRET_KEY") or ""
        ip_hash = hashlib.sha256(f"{salt}:{ip}".encode()).hexdigest() if ip else None
        db.execute("INSERT INTO pk_login_events (user_id, event_type, ip_hash, country, country_code, region, city, "
                   "latitude, longitude, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (user_id, event_type, ip_hash, g["country"], g["country_code"], g["region"], g["city"],
                    g["latitude"], g["longitude"], db.now()))
    except Exception as e:
        current_app.logger.warning("login place not recorded: %s", e)
