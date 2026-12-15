"""PKBS home logo (D154, now the turning mandala of D159): which language its four words use today.

The home page shows a slowly turning gold wheel carrying four words (పెళ్ళిచూపులు, కుటుంబాలు, బంధుత్వాలు,
సంబరాలు) that light up one by one round a glowing P, which then becomes PKBS.
The words change language every day, in turn: English, Telugu, Hindi, Tamil, Kannada. The letters PKBS stay.
"""
from datetime import date

# (code, font size in the logo, the four words P K B S)
LANGS = [
    ("en", 26, ("Meeting", "Families", "Relations", "Celebrations")),
    ("te", 30, ("పెళ్ళిచూపులు", "కుటుంబాలు", "బంధుత్వాలు", "సంబరాలు")),
    ("hi", 30, ("रिश्ता देखना", "परिवार", "रिश्ते", "उत्सव")),
    ("ta", 21, ("பெண் பார்த்தல்", "குடும்பங்கள்", "உறவுகள்", "கொண்டாட்டங்கள்")),
    ("kn", 23, ("ಹೆಣ್ಣು ನೋಡುವುದು", "ಕುಟುಂಬಗಳು", "ಬಂಧುತ್ವಗಳು", "ಸಂಭ್ರಮಗಳು")),
]


def words_for(day=None):
    """Today's language for the logo: {"lang", "size", "words"}. Day 1 of the cycle is English."""
    day = day or date.today()
    code, size, words = LANGS[day.toordinal() % len(LANGS)]
    return {"lang": code, "size": size, "words": words}
