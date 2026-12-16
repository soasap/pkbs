"""PKBS home logo (D154, now the turning mandala of D159): which language its four words use today.

The home page shows a slowly turning gold wheel carrying four words (పెళ్ళిచూపులు, కుటుంబాలు, బంధుత్వాలు,
సంబరాలు) that light up one by one round a glowing P, which then becomes PKBS.
D162 (Suresh garu): the words follow the language the visitor picks on the site: English normally, Telugu after
"తెలుగు", and Hindi, Tamil, Kannada, Spanish or Japanese the day such a language is switched on (markets.py).
A language not listed here shows English. The letters PKBS stay.
"""
# (code, font size in the logo, the four words P K B S)
LANGS = [
    ("en", 26, ("Meeting", "Families", "Relations", "Celebrations")),
    ("te", 30, ("పెళ్ళిచూపులు", "కుటుంబాలు", "బంధుత్వాలు", "సంబరాలు")),
    ("hi", 30, ("रिश्ता देखना", "परिवार", "रिश्ते", "उत्सव")),
    ("ta", 21, ("பெண் பார்த்தல்", "குடும்பங்கள்", "உறவுகள்", "கொண்டாட்டங்கள்")),
    ("kn", 23, ("ಹೆಣ್ಣು ನೋಡುವುದು", "ಕುಟುಂಬಗಳು", "ಬಂಧುತ್ವಗಳು", "ಸಂಭ್ರಮಗಳು")),
    ("es", 22, ("Encuentro", "Familias", "Parientes", "Celebraciones")),
    ("ja", 26, ("お見合い", "家族", "親戚", "お祝い")),
]


def words_for(lang=None):
    """The logo words in the page language ("te" for Telugu, anything else English): {"lang", "size", "words"}."""
    if lang is None:
        from app.services import i18n
        lang = i18n.lang()
    code, size, words = next((x for x in LANGS if x[0] == lang), LANGS[0])
    return {"lang": code, "size": size, "words": words}
