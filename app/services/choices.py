"""Lists used in forms and filters. Change them here and every page follows."""

CREATED_FOR = ["Myself", "My son", "My daughter", "My brother", "My sister", "My relative", "My friend"]
GENDERS = ["Woman", "Man"]
MARITAL = ["Never married", "Divorced", "Widowed", "Awaiting divorce", "Annulled"]
CHILDREN = ["No", "Yes, living with me", "Yes, not living with me"]
TONGUES = ["Assamese", "Bengali", "English", "Gujarati", "Hindi", "Kannada", "Kashmiri", "Konkani", "Malayalam",
           "Marathi", "Marwari", "Odia", "Punjabi", "Rajasthani", "Sindhi", "Tamil", "Telugu", "Tulu", "Urdu", "Other"]
# D166: no longer asked on the profile or used in search; kept only to read older profiles
RELIGIONS = ["Hindu", "Muslim", "Christian", "Sikh", "Jain", "Buddhist", "Parsi", "Jewish", "Spiritual",
             "No religion", "Other"]
US_STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
             "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
             "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
             "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey",
             "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
             "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
             "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"]
RESIDENCY = ["US citizen", "Green card", "H-1B / work visa", "Student visa", "Dependent visa", "Other"]
GREW_UP = ["United States", "India", "Canada", "United Kingdom", "Other"]
EDUCATION = ["High school", "Diploma", "Bachelor's", "Master's", "Doctorate", "Professional (MD, JD, CA ...)"]
EDU_RANK = {e: i for i, e in enumerate(EDUCATION)}
INCOME = ["Prefer not to say", "Under $50k", "$50k to $100k", "$100k to $150k", "$150k to $200k",
          "$200k to $300k", "Over $300k"]
DIET = ["Vegetarian", "Eggetarian", "Non-vegetarian", "Vegan", "Jain"]
YES_NO_SOMETIMES = ["No", "Occasionally", "Yes"]
# D139 lifestyle questions young members care about (asked in the Lifestyle step, used in the match score)
OPEN_TO_MOVE = ["Yes, anywhere", "Within my state", "No, I want to stay in my city"]
WANT_CHILDREN = ["Yes", "Maybe later", "No"]
AFTER_MARRIAGE = ["Live with parents", "Own home, near family", "Own home", "Open to talk"]
PETS = ["I have pets", "I love pets", "No pets, please", "Not fussed"]
# D140 who runs the profile (sign-up)
RUN_BY = {"self": "I run it, my family supports", "family": "My parents run it with me (the final yes is mine)"}
FAMILY_TYPE = ["Nuclear", "Joint", "Other"]
FAMILY_VALUES = ["Traditional", "Moderate", "Liberal"]
STARS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
         "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
         "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
         "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
RASIS = ["Mesha (Aries)", "Vrishabha (Taurus)", "Mithuna (Gemini)", "Karka (Cancer)", "Simha (Leo)",
         "Kanya (Virgo)", "Tula (Libra)", "Vrischika (Scorpio)", "Dhanu (Sagittarius)", "Makara (Capricorn)",
         "Kumbha (Aquarius)", "Meena (Pisces)"]
MANGLIK = ["No", "Yes", "Partial", "Don't know"]
PHOTO_VISIBILITY = {"members": "All logged-in members", "accepted": "Only people whose interest I accepted",
                    "hidden": "Nobody (hidden)"}
REPORT_REASONS = ["Fake profile", "Asking for money", "Rude or abusive", "Already married", "Inappropriate photos",
                  "Underage", "Other"]
# ---- fields added from Shaadi.com and BharatMatrimony profiles ----
PHYSICAL_STATUS = ["Normal", "Physically challenged"]
WEIGHTS = ["Under 45 kg (99 lb)", "45-50 kg (99-110 lb)", "50-55 kg (110-121 lb)", "55-60 kg (121-132 lb)",
           "60-65 kg (132-143 lb)", "65-70 kg (143-154 lb)", "70-75 kg (154-165 lb)", "75-80 kg (165-176 lb)",
           "80-90 kg (176-198 lb)", "90-100 kg (198-220 lb)", "Over 100 kg (220 lb)"]
BODY_TYPE = ["Slim", "Average", "Athletic", "Heavy"]
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Don't know"]
COUNTRIES = ["United States", "India", "Canada", "United Kingdom", "Australia", "Other"]
INDIA_STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi", "Goa", "Gujarat",
                "Haryana", "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala",
                "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha",
                "Puducherry", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
                "Uttar Pradesh", "Uttarakhand", "West Bengal", "Not from India"]
EMPLOYED_IN = ["Private company", "Government / public sector", "Business / self-employed", "Defence",
               "Not working", "Student"]
NOT_WORKING = {"Not working", "Student"}       # then profession, employer and work place are not asked (D70)
FAMILY_STATUS = ["Middle class", "Upper middle class", "Rich / affluent"]
COUNTS = ["0", "1", "2", "3", "4", "5+"]
HOBBIES = ["Music", "Singing", "Dancing", "Movies", "Reading", "Writing", "Cooking", "Travel", "Photography",
           "Painting / art", "Gardening", "Yoga", "Fitness / gym", "Running", "Hiking", "Cricket", "Tennis",
           "Badminton", "Chess", "Volunteering", "Temple / spiritual activities", "Classical arts", "Technology",
           "Video games", "Pets"]
HOROSCOPE_MATCH = ["Must", "Not necessary"]
CONTACT_RELATION = ["Self", "Father", "Mother", "Brother", "Sister", "Relative", "Friend"]
CALL_TIME = ["Morning", "Afternoon", "Evening", "Weekends only", "Any time"]
DOESNT_MATTER = "Doesn't matter"

HEIGHTS = list(range(137, 214))       # centimetres, 4'6" to 7'0"


def height_label(cm) -> str:
    if not cm:
        return ""
    inches = round(int(cm) / 2.54)
    return f"{inches // 12}'{inches % 12}\" ({cm} cm)"

# Caste (D67, D165, D166). Required. There is no Religion box (D166: PKBS is for Hindu Telugu families); a family
# of any other faith or community chooses "Other" and types what they want to show.
# D165: Telugu communities of Andhra Pradesh and Telangana, A to Z ("Prefer not to say" last). When Karnataka,
# Tamil Nadu and Kerala communities open, their castes and sub-divisions are added the same way.
CASTES = sorted([
    "Agnikula Kshatriya", "Arya Vysya / Komati", "Balija", "Boya / Valmiki", "Brahmin - Niyogi", "Brahmin - Vaidiki",
    "Brahmin - Other", "Devanga", "Erukala", "Gandla / Teli", "Gangaputra", "Gavara", "Golla / Yadava", "Gond",
    "Goud / Gouda", "Jangam", "Kalinga", "Kamma / Chowdary", "Kapu", "Koya", "Kshatriya / Raju", "Kummari",
    "Kuruma / Kuruba", "Lambadi / Banjara / Sugali", "Madiga", "Mala", "Medari", "Mudiraj / Mutrasi", "Munnuru Kapu",
    "Nayi Brahmin", "Ontari", "Padmashali", "Perika", "Rajaka / Chakali", "Reddy", "Sagara / Uppara", "Settibalija",
    "Telaga", "Turpu Kapu", "Vadabalija", "Vaddera", "Velama", "Viswabrahmin / Vishwakarma",
]) + ["Prefer not to say"]
CASTE_OTHER = "Other"

# Where you live (D68): United States or India; the State list follows the country picked.
LIVE_COUNTRIES = ["United States", "India"]

# Family lives in (D71): India or the United States, then a state from that country, then the city.
FAMILY_COUNTRIES = ["United States", "India"]
STATES_BY_COUNTRY = {"United States": US_STATES, "India": INDIA_STATES}
# Each brother / sister (D71): elder or younger, married or not.
SIB_AGE = ["Elder", "Younger"]
SIB_MARRIED = ["Married", "Not married"]
SIB_MAX = 5



# D94: each parent's heritage (optional). Languages / communities first, then "outside India" choices.
HERITAGE = ["Telugu", "Kannada", "Tamil", "Malayalam", "Marathi", "Hindi", "Gujarati", "Bengali", "Punjabi", "Odia",
            "Other Indian", "American", "European", "African", "East Asian", "Latin American", "Middle Eastern", "Other"]
HERITAGE_COUNTRIES = ["India", "United States", "Canada", "United Kingdom", "Sri Lanka", "Nepal", "Other"]
MIXED_PREF = [DOESNT_MATTER, "Open to mixed", "Same heritage only"]   # each fits pref_mixed VARCHAR(20)

# D115: kinds of wedding businesses (the Wedding services page, wedding services, the wedding plan checklist).
# Kept here only - the database does not limit them, so a new kind is one line.
VENDOR_KINDS = ["Hall", "Resort", "Priest", "Caterer", "Decorator", "Photographer", "Videographer", "Makeup", "Mehendi",
                "Music", "Jewelry", "Clothing", "Invitations", "Planner", "Transport", "Sweets", "Other"]
VENDOR_KIND_LABELS = {"Hall": "Banquet hall", "Resort": "Resort / destination venue", "Priest": "Priest (Pandit)",
                      "Caterer": "Caterer", "Decorator": "Decorator / mandap", "Photographer": "Photographer",
                      "Videographer": "Videographer", "Makeup": "Makeup & hair", "Mehendi": "Mehendi artist",
                      "Music": "Music / DJ / band", "Jewelry": "Jewelry", "Clothing": "Sarees & sherwanis",
                      "Invitations": "Invitations & cards", "Planner": "Wedding planner", "Transport": "Cars & transport",
                      "Sweets": "Sweets & cake", "Other": "Other"}
PLAN_START_KINDS = ["Hall", "Priest", "Caterer", "Decorator", "Photographer", "Makeup", "Mehendi", "Music", "Clothing", "Invitations"]
