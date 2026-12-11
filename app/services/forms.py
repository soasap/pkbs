"""Profile form, step by step.

Each step is a list of fields: (column, label, kind, options, required).
kind: text, textarea, select, multi (several choices), date, height, number.
One template (profile/edit.html) draws any step from this list, so adding a field = adding one line here.
"""
from datetime import date

from app.services import choices as C

STEPS = {
    "basics": ("About the person", [
        ("created_for", "This profile is for", "select", C.CREATED_FOR, True),
        ("first_name", "First name", "text", None, True),
        ("last_name", "Last name (shown only after you both accept)", "text", None, True),
        ("height_cm", "Height", "height", None, True),
        ("marital_status", "Marital status", "select", C.MARITAL, True),
        ("has_children", "Children", "select", C.CHILDREN, False),
        ("mother_tongue", "Mother tongue", "select", C.TONGUES, True),
        ("religion", "Religion", "select", C.RELIGIONS, True),
        ("community", "Community / caste (optional)", "text", None, False),
        ("community_no_bar", "Community no bar (open to all communities)", "check", None, False),
    ]),
    "location": ("Where they live", [
        ("city", "City", "text", None, True),
        ("state", "State", "select", C.US_STATES, True),
        ("residency", "Residency status", "select", C.RESIDENCY, False),
        ("grew_up_in", "Grew up in", "select", C.GREW_UP, False),
    ]),
    "career": ("Education and career", [
        ("education", "Highest education", "select", C.EDUCATION, True),
        ("education_field", "Field of study", "text", None, False),
        ("profession", "Profession", "text", None, True),
        ("employer", "Employer (optional)", "text", None, False),
        ("income", "Annual income", "select", C.INCOME, False),
    ]),
    "family": ("Family", [
        ("family_type", "Family type", "select", C.FAMILY_TYPE, False),
        ("family_values", "Family values", "select", C.FAMILY_VALUES, False),
        ("father_occupation", "Father's occupation", "text", None, False),
        ("mother_occupation", "Mother's occupation", "text", None, False),
        ("siblings", "Brothers and sisters", "text", None, False),
    ]),
    "lifestyle": ("Lifestyle", [
        ("diet", "Diet", "select", C.DIET, False),
        ("smoke", "Smokes", "select", C.YES_NO_SOMETIMES, False),
        ("drink", "Drinks", "select", C.YES_NO_SOMETIMES, False),
    ]),
    "horoscope": ("Horoscope (optional)", [
        ("star", "Star (nakshatra)", "select", C.STARS, False),
        ("rasi", "Rasi (moon sign)", "select", C.RASIS, False),
        ("manglik", "Manglik / chevvai dosham", "select", C.MANGLIK, False),
        ("birth_time", "Time of birth (HH:MM)", "text", None, False),
        ("birth_place", "Place of birth", "text", None, False),
    ]),
    "about": ("In their own words", [
        ("about", "About me (values, interests, what makes them happy). Please don't add phone numbers or "
                  "emails here.", "textarea", None, True),
        ("phone", "Phone (shared only after you both accept)", "text", None, False),
    ]),
    "partner": ("Partner preferences", [
        ("pref_age_min", "Age from", "number", None, False),
        ("pref_age_max", "Age to", "number", None, False),
        ("pref_height_min", "Height from", "height", None, False),
        ("pref_height_max", "Height to", "height", None, False),
        ("pref_marital", "Marital status", "multi", C.MARITAL, False),
        ("pref_religions", "Religion", "multi", C.RELIGIONS, False),
        ("pref_tongues", "Mother tongue", "multi", C.TONGUES, False),
        ("pref_states", "Lives in (states)", "multi", C.US_STATES, False),
        ("pref_education", "Education at least", "select", C.EDUCATION, False),
        ("pref_diet", "Diet", "select", ["Any"] + C.DIET, False),
    ]),
}
ORDER = list(STEPS) + ["photos"]
TEXT_LIMITS = {"about": 2000, "siblings": 120}


def clean(step: str, form) -> tuple[dict, list]:
    """Turns submitted form values into column values. Returns (values, problems)."""
    values, problems = {}, []
    for col, label, kind, options, required in STEPS[step][1]:
        if kind == "multi":
            picked = [x for x in form.getlist(col) if x in options]
            values[col] = "|".join(picked)
            continue
        if kind == "check":
            values[col] = 1 if form.get(col) else 0
            continue
        raw = (form.get(col) or "").strip()
        if kind == "select" and raw and raw not in options:
            raw = ""
        if kind in ("number", "height"):
            raw = int(raw) if raw.isdigit() else None
            if kind == "number" and raw is not None and not 18 <= raw <= 90:
                problems.append(f"{label}: please use an age between 18 and 90.")
                raw = None
            if kind == "height" and raw is not None and raw not in C.HEIGHTS:
                raw = None
        elif kind == "date":
            try:
                raw = date.fromisoformat(raw).isoformat()
            except ValueError:
                raw = None
        else:
            raw = raw[:TEXT_LIMITS.get(col, 80)] or None
        if required and not raw:
            problems.append(f"Please fill in: {label.split(' (')[0]}.")
        values[col] = raw
    if step == "about" and values.get("about") and looks_like_contact(values["about"]):
        problems.append("Please remove phone numbers, emails or links from 'About me'. "
                        "Contact details are shared safely after you both accept.")
    if step == "partner" and values.get("pref_age_min") and values.get("pref_age_max") \
            and values["pref_age_min"] > values["pref_age_max"]:
        problems.append("Partner age: 'from' should be smaller than 'to'.")
    return values, problems


def looks_like_contact(text: str) -> bool:
    import re
    t = text.lower()
    return bool(re.search(r"\d[\d\s().-]{8,}\d", t) or re.search(r"[\w.+-]+@[\w-]+\.\w", t)
                or "http" in t or "www." in t or "whatsapp" in t or "instagram" in t)
