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
        ("sub_caste", "Sub-caste (optional)", "text", None, False),
        ("gothram", "Gothram / gotra (optional)", "text", None, False),
        ("physical_status", "Physical status", "select", C.PHYSICAL_STATUS, False),
        ("weight", "Weight", "select", C.WEIGHTS, False),
        ("body_type", "Body type", "select", C.BODY_TYPE, False),
        ("blood_group", "Blood group", "select", C.BLOOD_GROUPS, False),
    ]),
    "location": ("Where they live", [
        ("city", "City", "text", None, True),
        ("state", "State", "select", C.US_STATES, True),
        ("residency", "Residency status", "select", C.RESIDENCY, False),
        ("grew_up_in", "Grew up in", "select", C.GREW_UP, False),
        ("citizenship", "Citizenship", "select", C.COUNTRIES, False),
        ("zip_code", "ZIP code (not shown to members)", "text", None, False),
        ("native_state", "Native state in India", "select", C.INDIA_STATES, False),
        ("native_place", "Native place / hometown", "text", None, False),
    ]),
    "career": ("Education and career", [
        ("education", "Highest education", "select", C.EDUCATION, True),
        ("education_field", "Field of study", "text", None, False),
        ("college", "College / university", "text", None, False),
        ("employed_in", "Employed in", "select", C.EMPLOYED_IN, False),
        ("profession", "Profession", "text", None, True),
        ("employer", "Employer (optional)", "text", None, False),
        ("work_city", "Work location (city)", "text", None, False),
        ("income", "Annual income", "select", C.INCOME, False),
    ]),
    "family": ("Family", [
        ("family_type", "Family type", "select", C.FAMILY_TYPE, False),
        ("family_values", "Family values", "select", C.FAMILY_VALUES, False),
        ("family_status", "Family status", "select", C.FAMILY_STATUS, False),
        ("family_location", "Family lives in", "text", None, False),
        ("father_occupation", "Father's occupation", "text", None, False),
        ("mother_occupation", "Mother's occupation", "text", None, False),
        ("brothers", "Brothers", "select", C.COUNTS, False),
        ("brothers_married", "Brothers married", "select", C.COUNTS, False),
        ("sisters", "Sisters", "select", C.COUNTS, False),
        ("sisters_married", "Sisters married", "select", C.COUNTS, False),
        ("siblings", "More about brothers and sisters", "text", None, False),
        ("about_family", "About our family", "textarea", None, False),
    ]),
    "lifestyle": ("Lifestyle", [
        ("diet", "Diet", "select", C.DIET, False),
        ("smoke", "Smokes", "select", C.YES_NO_SOMETIMES, False),
        ("drink", "Drinks", "select", C.YES_NO_SOMETIMES, False),
        ("hobbies", "Hobbies and interests", "multi", C.HOBBIES, False),
        ("languages_known", "Languages spoken", "multi", C.TONGUES, False),
    ]),
    "horoscope": ("Horoscope (optional)", [
        ("star", "Star (nakshatra)", "select", C.STARS, False),
        ("rasi", "Rasi (moon sign)", "select", C.RASIS, False),
        ("manglik", "Manglik / chevvai dosham", "select", C.MANGLIK, False),
        ("birth_time", "Time of birth (HH:MM)", "text", None, False),
        ("birth_place", "Place of birth", "text", None, False),
        ("horoscope_match", "Horoscope match", "select", C.HOROSCOPE_MATCH, False),
    ]),
    "about": ("In their own words", [
        ("about", "About me (values, interests, what makes them happy). Please don't add phone numbers or "
                  "emails here.", "textarea", None, True),
        ("phone", "Phone (shared only after you both accept)", "text", None, False),
        ("contact_person", "Contact person (shared only after you both accept)", "text", None, False),
        ("contact_relation", "Contact person is", "select", C.CONTACT_RELATION, False),
        ("alt_phone", "Other phone (shared only after you both accept)", "text", None, False),
        ("call_time", "Best time to call", "select", C.CALL_TIME, False),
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
        ("pref_community", "Community / caste (leave empty for any)", "text", None, False),
        ("pref_residency", "Residency status", "multi", C.RESIDENCY, False),
        ("pref_profession", "Profession (leave empty for any)", "text", None, False),
        ("pref_income", "Income at least", "select", C.INCOME, False),
        ("pref_smoke", "Smoking", "select", [C.DOESNT_MATTER, "No"], False),
        ("pref_drink", "Drinking", "select", [C.DOESNT_MATTER, "No", "Occasionally is fine"], False),
        ("pref_manglik", "Manglik", "select", [C.DOESNT_MATTER, "No", "Yes"], False),
        ("pref_physical", "Physical status", "select", [C.DOESNT_MATTER, "Normal"], False),
        ("pref_about", "What we are looking for, in our words", "textarea", None, False),
    ]),
}
ORDER = list(STEPS) + ["photos"]

# Small line icons for each step (SVG paths, 24x24), used by the step ribbon and the My page menu.
STEP_ICONS = {
    'basics': '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-7 8-7s8 3 8 7"/>',
    'location': '<path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    'career': '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5"/><path d="M22 9v6"/>',
    'family': '<circle cx="7" cy="7" r="3"/><circle cx="17" cy="7" r="3"/><circle cx="12" cy="13" r="2.5"/><path d="M2 20c0-3 2-6 5-6M22 20c0-3-2-6-5-6M8 21c0-2.5 2-4 4-4s4 1.5 4 4"/>',
    'lifestyle': '<path d="M2 20 9 8l4 7 3-4 6 9z"/><circle cx="18" cy="5" r="2"/>',
    'horoscope': '<path d="M12 2l2.6 6.3L21 9l-5 4.4L17.5 20 12 16.6 6.5 20 8 13.4 3 9l6.4-.7z"/>',
    'about': '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M14 6l4 4"/>',
    'partner': '<circle cx="9" cy="14" r="5"/><circle cx="15" cy="14" r="5"/><path d="M9 4l1.5 3M15 4l-1.5 3"/>',
    'photos': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7l2-3h4l2 3"/><circle cx="12" cy="13.5" r="3.5"/>',
}
TEXT_LIMITS = {"about": 2000, "siblings": 120, "about_family": 1000, "pref_about": 1000, "college": 120,
               "sub_caste": 80, "gothram": 60, "zip_code": 10, "contact_person": 60, "alt_phone": 30,
               "pref_community": 200, "pref_profession": 200}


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
    for col in ("about_family", "pref_about"):
        if values.get(col) and looks_like_contact(values[col]):
            problems.append("Please remove phone numbers, emails or links from the text boxes. "
                            "Contact details are shared safely after you both accept.")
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
