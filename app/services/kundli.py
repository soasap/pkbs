"""Kundli match: Ashta Koota Guna Milan, 36 points (requirement D61).

Uses only the star (nakshatra) and rasi (moon sign) that both people put on their profiles.
Eight checks (kootas): Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8.
The result is a guide only. Families should still ask their own priest or astrologer:
real charts also use birth time and place, Manglik dosha and the exceptions (parihara) a priest checks.
"""
from app.services import choices

STARS, RASIS = choices.STARS, choices.RASIS

# ---- tables by rasi (0 = Mesha ... 11 = Meena) ----
VARNA = [3, 2, 1, 4, 3, 2, 1, 4, 3, 2, 1, 4]            # 4 Brahmin, 3 Kshatriya, 2 Vaishya, 1 Shudra
VASHYA = ["C", "C", "M", "J", "V", "M", "M", "K", "M", "J", "M", "J"]   # Chatushpad, Manava, Jalachara, Vanachara, Keeta
VASHYA_PTS = {  # row = groom, column = bride
    "C": {"C": 2, "M": 1, "J": 1, "V": .5, "K": 1}, "M": {"C": 0, "M": 2, "J": .5, "V": 0, "K": 1},
    "J": {"C": 1, "M": .5, "J": 2, "V": 1, "K": 1}, "V": {"C": 0, "M": 0, "J": 0, "V": 2, "K": 0},
    "K": {"C": 1, "M": 1, "J": 1, "V": 0, "K": 2}}
LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
FRIENDS = {"Sun": ({"Moon", "Mars", "Jupiter"}, {"Venus", "Saturn"}),
           "Moon": ({"Sun", "Mercury"}, set()),
           "Mars": ({"Sun", "Moon", "Jupiter"}, {"Mercury"}),
           "Mercury": ({"Sun", "Venus"}, {"Moon"}),
           "Jupiter": ({"Sun", "Moon", "Mars"}, {"Mercury", "Venus"}),
           "Venus": ({"Mercury", "Saturn"}, {"Sun", "Moon"}),
           "Saturn": ({"Mercury", "Venus"}, {"Sun", "Moon", "Mars"})}

# ---- tables by star (0 = Ashwini ... 26 = Revati) ----
YONI = ["Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep", "Cat", "Rat", "Rat", "Cow",
        "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer", "Deer", "Dog", "Monkey", "Mongoose", "Monkey", "Lion",
        "Horse", "Lion", "Cow", "Elephant"]
ENEMY_YONI = [{"Horse", "Buffalo"}, {"Elephant", "Lion"}, {"Sheep", "Monkey"}, {"Serpent", "Mongoose"},
              {"Dog", "Deer"}, {"Cat", "Rat"}, {"Cow", "Tiger"}]
GANA = {0: "Deva", 4: "Deva", 6: "Deva", 7: "Deva", 12: "Deva", 14: "Deva", 16: "Deva", 21: "Deva", 26: "Deva",
        1: "Manushya", 3: "Manushya", 5: "Manushya", 10: "Manushya", 11: "Manushya", 19: "Manushya",
        20: "Manushya", 24: "Manushya", 25: "Manushya"}                      # the rest are Rakshasa
NADI = ["Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi"]               # repeats every 6 stars


def _idx(value, names):
    """'Mesha (Aries)' -> 0. None when the profile has no value."""
    return names.index(value) if value in names else None


def _maitri(a, b):
    if a == b:
        return 5
    def feel(x, y):                                      # 2 friend, 1 neutral, 0 enemy
        f, e = FRIENDS[x]
        return 2 if y in f else 0 if y in e else 1
    pair = sorted([feel(a, b), feel(b, a)])
    return {(2, 2): 5, (1, 2): 4, (1, 1): 3, (0, 2): 1, (0, 1): .5, (0, 0): 0}[tuple(pair)]


def _gana(a, b):
    ga, gb = GANA.get(a, "Rakshasa"), GANA.get(b, "Rakshasa")
    if ga == gb:
        return 6
    return {frozenset({"Deva", "Manushya"}): 5, frozenset({"Deva", "Rakshasa"}): 1}.get(frozenset({ga, gb}), 0)


def match(groom: dict, bride: dict):
    """Returns {"total", "rows": [(name, got, max, note)], "verdict"} or None when a star or rasi is missing."""
    gs, bs = _idx(groom.get("star"), STARS), _idx(bride.get("star"), STARS)
    gr, br = _idx(groom.get("rasi"), RASIS), _idx(bride.get("rasi"), RASIS)
    if None in (gs, bs, gr, br):
        return None
    rows = []
    rows.append(("Varna", 1 if VARNA[gr] >= VARNA[br] else 0, 1, "Work and outlook"))
    rows.append(("Vashya", VASHYA_PTS[VASHYA[gr]][VASHYA[br]], 2, "Mutual attraction"))
    tara = 0.0
    for a, b in ((bs, gs), (gs, bs)):                    # counted both ways, 1.5 each
        if ((b - a) % 27 + 1) % 9 not in (3, 5, 7):
            tara += 1.5
    rows.append(("Tara", tara, 3, "Health and luck"))
    ya, yb = YONI[gs], YONI[bs]
    rows.append(("Yoni", 4 if ya == yb else 0 if {ya, yb} in ENEMY_YONI else 2, 4, "Physical harmony"))
    rows.append(("Graha Maitri", _maitri(LORD[gr], LORD[br]), 5, "Friendship of minds"))
    rows.append(("Gana", _gana(gs, bs), 6, "Temperament"))
    d = (gr - br) % 12 + 1
    rows.append(("Bhakoot", 0 if d in (2, 12, 5, 9, 6, 8) else 7, 7, "Family welfare"))
    rows.append(("Nadi", 0 if NADI[gs % 6] == NADI[bs % 6] else 8, 8, "Health of children"))
    total = sum(r[1] for r in rows)
    verdict = ("Very good match" if total >= 28 else "Good match" if total >= 24
               else "Acceptable match" if total >= 18 else "Low match")
    return {"total": total, "rows": rows, "verdict": verdict}


def for_pair(a: dict, b: dict):
    """Works out who is the groom and who the bride from the profiles' gender."""
    if a.get("gender") == "Man" and b.get("gender") == "Woman":
        return match(a, b)
    if a.get("gender") == "Woman" and b.get("gender") == "Man":
        return match(b, a)
    return None
