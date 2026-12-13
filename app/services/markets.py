"""Communities PKBS serves (D92). Today: Telugu families in the US. The plan: next the other South Indian
communities (Kannada, Tamil, Malayalam), later the North Indian ones, and later families living in India.

To open a new community:
  1. Set "on": True below.
  2. Add its words to the site in app/services/i18n.py (a dictionary like TE, listed in DICTS).
     Until then its families simply see English; nothing breaks.
  3. Add its mother tongue / communities to app/services/choices.py if they are missing.
The team structure (Pelli Pedda -> State Coordinator -> Regional Manager -> Super Admin) works the same for every
community; posts are per US state / region today.
"""

COMMUNITIES = [
    # code, name in English, own script, language code, open now?
    {"code": "telugu", "name": "Telugu", "native": "తెలుగు", "lang": "te", "on": True},
    {"code": "kannada", "name": "Kannada", "native": "ಕನ್ನಡ", "lang": "kn", "on": False},
    {"code": "tamil", "name": "Tamil", "native": "தமிழ்", "lang": "ta", "on": False},
    {"code": "malayalam", "name": "Malayalam", "native": "മലയാളം", "lang": "ml", "on": False},
    # later: Hindi, Marathi, Gujarati, Bengali, Punjabi ... (North India)
]


def open_communities() -> list:
    return [c for c in COMMUNITIES if c["on"]]


def site_languages(dicts: dict) -> dict:
    """English plus the language of every open community that already has a word list."""
    langs = {"en": "English"}
    for c in open_communities():
        if c["lang"] in dicts:
            langs[c["lang"]] = c["native"]
    return langs
