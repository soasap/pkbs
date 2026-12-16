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
        ("community", "Caste", "caste", C.CASTES, True),
        ("sub_caste", "Sub-caste (optional)", "text", None, False),
        ("community_no_bar", "Community no bar (open to all communities)", "check", None, False),
        ("gothram", "Gothram / gotra (optional)", "text", None, False),
        ("physical_status", "Physical status", "select", C.PHYSICAL_STATUS, False),
        ("weight", "Weight", "select", C.WEIGHTS, False),
        ("body_type", "Body type", "select", C.BODY_TYPE, False),
        ("blood_group", "Blood group", "select", C.BLOOD_GROUPS, False),
    ]),
    "location": ("Where you live", [
        # left column: country, state, city, native state, native place; right column: the rest
        ("country", "Country", "select", C.LIVE_COUNTRIES, True),
        ("residency", "Residency status", "select", C.RESIDENCY, False),
        ("state", "State", "cstate", "country", True),
        ("citizenship", "Citizenship", "select", C.COUNTRIES, False),
        ("city", "City", "text", None, True),
        ("grew_up_in", "Grew up in", "select", C.GREW_UP, False),
        ("native_state", "Native state in India", "select", C.INDIA_STATES, False),
        ("zip_code", "ZIP code (not shown to members)", "text", None, False),
        ("native_place", "Native place / hometown", "text", None, False),
    ]),
    "career": ("Education and career", [
        ("education", "Highest education", "select", C.EDUCATION, True),
        ("education_field", "Field of study", "text", None, False),
        ("college", "College / university", "text", None, False),
        ("employed_in", "Working status", "select", C.EMPLOYED_IN, True),
        ("profession", "Profession", "text", None, False),     # needed when working (see validate)
        ("employer", "Employer (optional)", "text", None, False),
        ("work_city", "Work location (city)", "text", None, False),
        ("income", "Annual income", "select", C.INCOME, False),
    ]),
    "family": ("Family", [
        # left column: where the family lives (one under the other); right column: type, values, status
        ("family_country", "Family lives in: Country", "select", C.FAMILY_COUNTRIES, False),
        ("family_type", "Family type", "select", C.FAMILY_TYPE, False),
        ("family_state", "Family lives in: State", "cstate", "family_country", False),
        ("family_values", "Family values", "select", C.FAMILY_VALUES, False),
        ("family_city", "Family lives in: City", "text", None, False),
        ("family_status", "Family status", "select", C.FAMILY_STATUS, False),
        ("father_occupation", "Father's occupation", "text", None, False),
        ("father_caste", "Father's caste", "caste", C.CASTES, False),
        ("mother_occupation", "Mother's occupation", "text", None, False),
        ("mother_caste", "Mother's caste", "caste", C.CASTES, False),
        ("father_country", "Father's country of origin", "select", C.HERITAGE_COUNTRIES, False),
        ("father_heritage", "Father's heritage (language / community)", "select", C.HERITAGE, False),
        ("mother_country", "Mother's country of origin", "select", C.HERITAGE_COUNTRIES, False),
        ("mother_heritage", "Mother's heritage (language / community)", "select", C.HERITAGE, False),
        ("brothers", "Brothers", "siblings", C.COUNTS, False),
        ("sisters", "Sisters", "siblings", C.COUNTS, False),
        ("siblings", "More about brothers and sisters", "text", None, False),
        ("about_family", "About our family", "textarea", None, False),
    ]),
    "lifestyle": ("Lifestyle", [
        ("diet", "Diet", "select", C.DIET, False),
        ("smoke", "Smokes", "select", C.YES_NO_SOMETIMES, False),
        ("drink", "Drinks", "select", C.YES_NO_SOMETIMES, False),
        ("open_to_move", "Open to moving to another city", "select", C.OPEN_TO_MOVE, False),        # D139
        ("want_children", "Want children", "select", C.WANT_CHILDREN, False),
        ("after_marriage", "Where to live after marriage", "select", C.AFTER_MARRIAGE, False),
        ("pets", "Pets", "select", C.PETS, False),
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
        ("pref_mixed", "Mixed heritage (one parent from another community or country)", "select", C.MIXED_PREF, False),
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
        if kind == "select" and not raw and len(options) == 1:     # Country: United States only for now
            raw = options[0]
        if kind == "cstate":                     # a state from the country picked just above
            country = (form.get(options) or "").strip()
            if raw not in C.STATES_BY_COUNTRY.get(country, []):
                raw = ""
        if kind == "siblings":                   # how many, then elder/younger and married for each one
            raw = raw if raw in options else ""
            n = min(int(raw[0]), C.SIB_MAX) if raw else 0
            rows = []
            for i in range(1, n + 1):
                age = form.get(f"{col}_age_{i}") or ""
                mar = form.get(f"{col}_mar_{i}") or ""
                rows.append(f"{age if age in C.SIB_AGE else ''}:{mar if mar in C.SIB_MARRIED else ''}")
            values[col + "_detail"] = "|".join(rows) or None
            values[col + "_married"] = str(sum(1 for r in rows if r.endswith(":Married"))) if raw else None
            values[col] = raw or None
            continue
        if kind == "caste":                      # D165: from the list, or Other + typed in; only for Hindu families
            if form.get("religion") is not None and (form.get("religion") or "") not in C.CASTE_RELIGIONS \
                    and col == "community":
                values[col] = None               # another religion: no caste asked
                continue
            if raw == C.CASTE_OTHER:
                raw = (form.get(col + "_other") or "").strip()[:TEXT_LIMITS.get(col, 80)]
                if not raw:
                    problems.append("Caste: you chose Other, please type your caste.")
                    values[col] = None
                    continue
            elif raw not in options:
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
        if required and not raw and not (kind == "caste" and col == "community"
                                         and (form.get("religion") or "") not in C.CASTE_RELIGIONS):
            problems.append(f"Please fill in: {label.split(' (')[0]}.")
        values[col] = raw
    for col in ("about_family", "pref_about"):
        if values.get(col) and looks_like_contact(values[col]):
            problems.append("Please remove phone numbers, emails or links from the text boxes. "
                            "Contact details are shared safely after you both accept.")
    if step == "about" and values.get("about") and looks_like_contact(values["about"]):
        problems.append("Please remove phone numbers, emails or links from 'About me'. "
                        "Contact details are shared safely after you both accept.")
    if step == "family":                         # old free-text line, kept for older pages
        values["family_location"] = ", ".join(x for x in (values.get("family_city"), values.get("family_state"),
                                                          values.get("family_country")) if x) or None
    if step == "career":
        if values.get("employed_in") in C.NOT_WORKING:
            for col in WORK_FIELDS:
                values[col] = None
        elif values.get("employed_in") and not values.get("profession"):
            problems.append("Please fill in: Profession.")
    if step == "partner" and values.get("pref_age_min") and values.get("pref_age_max") \
            and values["pref_age_min"] > values["pref_age_max"]:
        problems.append("Partner age: 'from' should be smaller than 'to'.")
    return values, problems


# Place fields (country, state, city): the browser's saved-address autofill is switched off on them (D72).
PLACE_FIELDS = {"country", "state", "city", "family_country", "family_state", "family_city", "native_state", "native_place"}
WIDE_KINDS = {"textarea", "multi", "check"}


def layout(step: str) -> list:
    """The page rows for a step: two fields side by side (left, right), in the order listed above.
    A wide field (long text, several choices, a tick box) gets a row of its own.
    Because the lists put Country, State and City one after another with a partner field between,
    they always line up one under the other in the left column (D72)."""
    rows, pair = [], []
    for field in STEPS[step][1]:
        if field[2] in WIDE_KINDS:
            if pair:
                rows.append(pair)
                pair = []
            rows.append([field])
        else:
            pair.append(field)
            if len(pair) == 2:
                rows.append(pair)
                pair = []
    if pair:
        rows.append(pair)
    return rows

# Asked only when the person is working (Working status is not "Not working" or "Student").
WORK_FIELDS = {"profession", "employer", "work_city", "income"}


def looks_like_contact(text: str) -> bool:
    import re
    t = text.lower()
    return bool(re.search(r"\d[\d\s().-]{8,}\d", t) or re.search(r"[\w.+-]+@[\w-]+\.\w", t)
                or "http" in t or "www." in t or "whatsapp" in t or "instagram" in t)
