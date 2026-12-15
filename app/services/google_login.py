"""Sign in with Google (D155): one click to log in or to start joining, for members only.

How it works
  1. "Continue with Google" -> /account/google sends the visitor to Google's own sign-in page.
  2. Google sends them back to /account/google/back with a one-time code. We swap it for Google's signed
     ID token and ask Google to check it (tokeninfo). We keep only the email, and only when Google says it is verified.
  3. Email already a member -> logged in. New email -> the join page, with the email filled in and no password
     needed; they still choose bride or groom, name, date of birth and accept the Terms.
  Staff (Matchmakers, Super Admins) cannot use it: they keep password plus code.

Settings (Render Environment and laptop .env, never in Git):
  GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET  from Google Cloud Console > APIs & Services > Credentials >
  OAuth client ID (Web application). Authorised redirect URI: https://<your site>/account/google/back
  Without both, the Google button does not show and the routes say "not switched on".
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
INFO_URL = "https://oauth2.googleapis.com/tokeninfo"


def enabled() -> bool:
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))


def auth_url(state: str, back: str) -> str:
    q = {"client_id": os.getenv("GOOGLE_CLIENT_ID"), "redirect_uri": back, "response_type": "code",
         "scope": "openid email", "state": state, "prompt": "select_account"}
    return f"{AUTH_URL}?{urllib.parse.urlencode(q)}"


def _post(url: str, data: dict) -> dict:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def _get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode())


def email_from_code(code: str, back: str) -> str | None:
    """The member's verified Google email, or None when anything does not check out."""
    try:
        tok = _post(TOKEN_URL, {"code": code, "client_id": os.getenv("GOOGLE_CLIENT_ID"),
                                "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"), "redirect_uri": back,
                                "grant_type": "authorization_code"})
        info = _get(f"{INFO_URL}?{urllib.parse.urlencode({'id_token': tok.get('id_token', '')})}")
    except (urllib.error.URLError, ValueError, TimeoutError):
        return None
    if info.get("aud") != os.getenv("GOOGLE_CLIENT_ID") or info.get("iss") not in ("accounts.google.com",
                                                                                   "https://accounts.google.com"):
        return None
    if str(info.get("email_verified")).lower() != "true" or not info.get("email"):
        return None
    return info["email"].strip().lower()
