"""PKBS temple-arch logo (D154): which language its four hanging words use today.

The home page shows the temple arch with a marigold toran. Four tassels hang from the toran, one above each
letter P K B S, and light up one by one (పెళ్ళిచూపులు, కుటుంబాలు, బంధుత్వాలు, సంబరాలు), then PKBS glows.
The words change language every day, in turn: English, Telugu, Hindi, Tamil, Kannada. The letters PKBS stay.
"""
from datetime import date

# (code, font size in the logo, the four words P K B S)
LANGS = [
    ("en", 18, ("Meeting", "Families", "Relations", "Celebrations")),
    ("te", 20, ("పెళ్ళిచూపులు", "కుటుంబాలు", "బంధుత్వాలు", "సంబరాలు")),
    ("hi", 20, ("रिश्ता देखना", "परिवार", "रिश्ते", "उत्सव")),
    ("ta", 14, ("பெண் பார்த்தல்", "குடும்பங்கள்", "உறவுகள்", "கொண்டாட்டங்கள்")),
    ("kn", 15, ("ಹೆಣ್ಣು ನೋಡುವುದು", "ಕುಟುಂಬಗಳು", "ಬಂಧುತ್ವಗಳು", "ಸಂಭ್ರಮಗಳು")),
]


def words_for(day=None):
    """Today's language for the logo: {"lang", "size", "words"}. Day 1 of the cycle is English."""
    day = day or date.today()
    code, size, words = LANGS[day.toordinal() % len(LANGS)]
    return {"lang": code, "size": size, "words": words}
