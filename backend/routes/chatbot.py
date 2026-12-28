# backend/routes/chatbot.py
# Lean Production-Grade RAG Chatbot Engine with Code-Mixed & Vernacular NLU
# Grounded with SQLite FTS5 Scheme Knowledge Base & Powered by Gemini 3.5 Flash Lite

import os
import re
import time
import hashlib
import json
import requests
from flask import Blueprint, request, jsonify
from database import get_db_connection, row_to_dict, acquire_rate_limit_slot

chatbot_bp = Blueprint('chatbot', __name__)

def get_client_ip():
    """Accurately extracts client IP behind Vercel / Render proxies."""
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"

# Canonical keywords mapping for code-mixed / vernacular terms
VERNACULAR_KEYWORD_MAP = {
    # Agriculture / Farming (Hindi, Tanglish, Tenglish, Minglish, Benglish, Kanglish)
    "farmer": [
        "farmer", "kisan", "fasal", "kheti", "krishi", "zameen", "crop", "agriculture",
        "tractor", "fertilizer", "seed", "beej",
        # Tamil
        "vivasaayam", "vivasayi", "uzhavan", "payir", "nilam", "velanmai",
        # Telugu
        "rythu", "vyavasayam", "panta", "bhoomi", "polam",
        # Marathi / Bengali / Kannada
        "shetkari", "sheti", "krishak", "chashi", "raitha", "krushi"
    ],
    "pm kisan": ["pm kisan", "pm-kisan", "pmkisan", "kisan samman", "rythu bhandhu", "kalia"],
    # Health / Insurance
    "health": [
        "health", "swasthya", "bimari", "ilaj", "hospital", "aspataal", "dawa",
        "ayushman", "ayushman bharat", "bima", "mediclaim", "medical",
        # Tamil & Telugu
        "maruthuvam", "udalnila", "aarokkiyam", "marunthu", "sikitchai", "aarogyam", "vaidyam", "aasupatri",
        # Bengali, Marathi, Kannada
        "shasthya", "chikitsha", "hashpatal", "aarogya", "upchar", "aaspatre"
    ],
    "ayushman bharat": ["ayushman bharat", "ayushman", "pmjay", "jan arogya", "aarogyasri", "innuyir"],
    # Education / Scholarship
    "scholarship": [
        "scholarship", "chhatravritti", "fellowship", "stipend", "padhai", "coaching",
        "shiksha", "vidyarthi", "tuition",
        # Tamil & Telugu
        "kalvi", "padipu", "udhavithogai", "chaduvu", "vidya", "fees",
        # Bengali, Marathi, Kannada
        "porashona", "shikkha", "britti", "shikshan", "shishyavrutti", "shikshana", "shishyavethana"
    ],
    "student": [
        "student", "vidyarthi", "school", "college", "university", "10th", "12th",
        "degree", "diploma", "iti", "post matric", "pre matric",
        "manavan", "manavi", "palli", "kalloori", "chhatro", "shala", "shale"
    ],
    # Women & Child
    "women": [
        "women", "mahila", "aurat", "beti", "ladki", "maternity", "garbhavati",
        "matru", "widow", "shg", "pradhan mantri matru vandana",
        # Tamil, Telugu, Marathi, Kannada, Bengali
        "pengal", "magalir", "thaai", "aadapaduchu", "stri", "ladki bahin", "gruhalakshmi", "mohila", "kanyashree"
    ],
    # Loans & Credit
    "loan": [
        "loan", "karz", "rin", "mudra", "credit", "kcc", "subvention", "interest", "borrow", "business loan",
        "kadan", "vatti", "appu", "runam", "vaddi", "reen", "karj", "saala"
    ],
    # Housing
    "housing": [
        "housing", "makan", "ghar", "awas", "pm awas", "kutcha", "shelter",
        "veedu", "kudisai", "illu", "gruha", "bari", "abashan", "gharkul", "mane", "vasathi"
    ],
    # Employment & Skill
    "employment": [
        "employment", "naukri", "rozgar", "job", "berozgari", "skill", "kaushal", "hunar", "unemployed", "training",
        "velai", "thozhil", "udyogam", "upadhi", "chakri", "kormo", "nokri", "kelasa"
    ],
    # Senior citizens & Pensions
    "pension": [
        "pension", "vriddha", "senior", "buddhe", "elderly", "old age", "vridha pension", "atal pension",
        "muthiyor", "oyvoothiyam", "vruddhapya", "bardhokko", "bhata", "shravan bal", "sandhya suraksha"
    ],
    # Divyangjan / Disability
    "disability": [
        "disability", "divyang", "viklang", "handicap", "udid", "differently abled",
        "maatru thiranaligal", "vikalamgula", "protibondhi", "angavikalara"
    ]
}

# State synonyms for geographic extraction
# Canonical mapping for family relationships across English, Hindi, Hinglish, and South/East/West regional variations
FAMILY_RELATION_MAP = {
    "father": [
        "father", "dad", "papa", "pitaji", "pita", "bauji", "abbu", "bapuji", "baap", "walid",
        "appa", "nanna", "baba", "thande"
    ],
    "mother": [
        "mother", "mom", "mummy", "mataji", "mata", "maa", "ammi", "aai", "maaji", "walida",
        "amma", "taai", "thaai"
    ],
    "spouse": [
        "husband", "wife", "spouse", "patni", "pati", "biwi", "shauhar", "begum", "mian", "ardhangini",
        "purushan", "manaivi", "mogudu", "pendlam", "bharta"
    ],
    "son": [
        "son", "beta", "ladka", "boy", "putra", "betey", "magan", "koduku", "chhele", "maga"
    ],
    "daughter": [
        "daughter", "beti", "ladki", "girl", "putri", "kanya", "gudiya", "magal", "koothuru", "meye", "magalu"
    ],
    "brother": [
        "brother", "bhai", "bhaiya", "bhrata", "sahodar", "veer", "anna", "thambi", "sahodaran", "annayya", "dada"
    ],
    "sister": [
        "sister", "behen", "didi", "behna", "bhagini", "akka", "thangai", "thangi", "sahodari", "chelli"
    ],
    "grandfather": [
        "grandfather", "grandpa", "dadaji", "dada", "nanaji", "nana", "baba", "thatha", "ajja", "thathayya", "dadu", "aaba"
    ],
    "grandmother": [
        "grandmother", "grandma", "dadiji", "dadi", "naniji", "nani", "dadi ma", "paati", "ajji", "ammamma", "dida", "aaji"
    ]
}

RELATION_LABELS = {
    "father": "Father",
    "mother": "Mother",
    "spouse": "Spouse",
    "son": "Son",
    "daughter": "Daughter",
    "brother": "Brother",
    "sister": "Sister",
    "grandfather": "Grandfather",
    "grandmother": "Grandmother"
}

STATE_MAP = {
    "up": "Uttar Pradesh", "uttar pradesh": "Uttar Pradesh",
    "mp": "Madhya Pradesh", "madhya pradesh": "Madhya Pradesh",
    "maharashtra": "Maharashtra", "mh": "Maharashtra",
    "bihar": "Bihar", "rajasthan": "Rajasthan", "gujarat": "Gujarat",
    "karnataka": "Karnataka", "tamil nadu": "Tamil Nadu", "tn": "Tamil Nadu",
    "kerala": "Kerala", "punjab": "Punjab", "haryana": "Haryana",
    "delhi": "Delhi", "west bengal": "West Bengal", "wb": "West Bengal",
    "odisha": "Odisha", "telangana": "Telangana", "andhra": "Andhra Pradesh",
    "ap": "Andhra Pradesh", "andhra pradesh": "Andhra Pradesh", "jharkhand": "Jharkhand", "assam": "Assam"
}


def get_api_key():
    """Retrieve Google Gemini API Key from environment"""
    return os.getenv("GEMINI_API_KEY")


def get_model_name():
    """Retrieve Gemini Model Name (defaults to gemini-3.5-flash-lite)"""
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    return model.lower().replace(" ", "-")


def extract_entities_and_slots(user_text):
    """
    Extracts conversational slots from user query (supporting Hinglish, Hindi, English).
    Identifies household relationship markers (father, mother, student sibling, elderly grandparent),
    demographics (age, gender, caste, state), occupations, and welfare domains.
    Returns: dict of extracted slots, list of matched domains, and search keywords
    """
    text = user_text.lower()
    slots = {}
    keywords = []

    # 0. Household relationship & conversational subject extraction
    for rel_key, aliases in FAMILY_RELATION_MAP.items():
        pattern = rf'\b(?:my|meri|mera|mere|for|hamare|unke|apne)?\s*({"|".join([re.escape(a) for a in aliases])})\b'
        if re.search(pattern, text):
            slots["relationship"] = rel_key
            slots["target_subject"] = RELATION_LABELS.get(rel_key, rel_key.capitalize())
            # Default gender inference if not otherwise explicitly stated
            if "gender" not in slots:
                if rel_key in ("father", "son", "brother", "grandfather"):
                    slots["gender"] = "male"
                elif rel_key in ("mother", "daughter", "sister", "grandmother"):
                    slots["gender"] = "female"
                elif rel_key == "spouse":
                    if re.search(r'\b(wife|biwi|patni|begum|ardhangini)\b', text):
                        slots["gender"] = "female"
                    elif re.search(r'\b(husband|pati|shauhar|mian)\b', text):
                        slots["gender"] = "male"
            # Grandparents imply senior citizen status
            if rel_key in ("grandfather", "grandmother"):
                slots["is_senior"] = True
                if "age" not in slots:
                    slots["age"] = 65
            break

    # 1. Age extraction
    age_match = re.search(r'\b(\d{1,2})\s*(?:saal|sal|years?|yr|varsh)?\b', text)
    if age_match:
        val = int(age_match.group(1))
        if 5 <= val <= 95:
            slots["age"] = val

    # 2. Gender extraction (explicit mentions override relation defaults)
    if re.search(r'\b(mahila|aurat|female|woman|women|ladki|girl)\b', text):
        slots["gender"] = "female"
    elif re.search(r'\b(male|man|purush|ladka|boy)\b', text):
        slots["gender"] = "male"
    elif re.search(r'\b(transgender|trans|third gender)\b', text):
        slots["gender"] = "transgender"

    # 3. Caste / Social Category
    if re.search(r'\b(sc|dalit|scheduled caste)\b', text):
        slots["caste"] = "sc"
    elif re.search(r'\b(st|adivasi|scheduled tribe|tribal)\b', text):
        slots["caste"] = "st"
    elif re.search(r'\b(obc|other backward)\b', text):
        slots["caste"] = "obc"
    elif re.search(r'\b(minority|muslim|sikh|christian|jain|buddhist)\b', text):
        slots["caste"] = "minority"
    elif re.search(r'\b(general|open)\b', text):
        slots["caste"] = "general"

    # 4. State extraction
    for key, full_name in STATE_MAP.items():
        if re.search(rf'\b{re.escape(key)}\b', text):
            slots["state"] = full_name
            break

    # 5. Occupation extraction (Pan-Indian vernacular code-mixed coverage)
    if re.search(r'\b(farmer|kisan|kisanon|kheti|fasal|agriculture|krishi|vivasayi|uzhavan|rythu|vyavasayam|shetkari|krishak|chashi|raitha)\b', text):
        slots["occupation"] = "farmer"
        keywords.append("farmer")
    elif re.search(r'\b(student|vidyarthi|padhai|college|school|10th|12th|iti|degree|scholarship|manavan|manavi|kalvi|chaduvu|porashona|shikshan|shikshana)\b', text):
        slots["occupation"] = "student"
        keywords.append("student")
    elif re.search(r'\b(homemaker|housewife|grihini|grihani)\b', text):
        slots["occupation"] = "homemaker"
        keywords.append("women")
    elif re.search(r'\b(unemployed|berozgar|berozgari|jobless|naukri|velai|upadhi|chakri|nokri|kelasa)\b', text):
        slots["occupation"] = "unemployed"
        keywords.append("employment")
    elif re.search(r'\b(senior|pensioner|vriddha|buddhe|elderly|old age|muthiyor|vruddhapya|bardhokko)\b', text):
        slots["occupation"] = "senior_citizen"
        slots["is_senior"] = True
        keywords.append("pension")
    elif re.search(r'\b(daily wage|mazdoor|majdoor|shramik|labour|construction|kooli|dinakooli|majuri|kamgar)\b', text):
        slots["occupation"] = "daily_wage"

    # 6. Special conditions & vulnerabilities
    if re.search(r'\b(widow|vidhwa|pativrata|destitute)\b', text):
        slots["is_widow"] = True
        slots["marital_status"] = "widowed"
        keywords.append("women")
    if re.search(r'\b(divyang|viklang|handicap|disabled|udid|blind|deaf)\b', text):
        slots["is_differently_abled"] = True
        keywords.append("disability")
    if re.search(r'\b(garbhavati|pregnant|maternity|prastuti)\b', text):
        slots["is_pregnant"] = True
        keywords.append("women")

    # 7. Domain keyword mapping
    matched_domains = set()
    for domain, aliases in VERNACULAR_KEYWORD_MAP.items():
        for alias in aliases:
            if re.search(rf'\b{re.escape(alias)}(?:s|es)?\b', text):
                matched_domains.add(domain)
                keywords.append(alias)
                break

    # 8. Devanagari Hindi slot & domain extraction
    if any('\u0900' <= ch <= '\u097F' for ch in user_text):
        hi_slot_map = {
            'किसान': ('occupation', 'farmer', 'farmer'),
            'खेती': ('occupation', 'farmer', 'farmer'),
            'कृषि': ('occupation', 'farmer', 'farmer'),
            'छात्र': ('occupation', 'student', 'student'),
            'विद्यार्थी': ('occupation', 'student', 'student'),
            'पढ़ाई': ('occupation', 'student', 'scholarship'),
            'छात्रवृत्ति': ('occupation', 'student', 'scholarship'),
            'बेरोजगार': ('occupation', 'unemployed', 'employment'),
            'नौकरी': ('occupation', 'unemployed', 'employment'),
            'रोजगार': ('occupation', 'unemployed', 'employment'),
        }
        for hi_word, (slot_k, slot_v, kw) in hi_slot_map.items():
            if hi_word in user_text:
                slots.setdefault(slot_k, slot_v)
                keywords.append(kw)
                matched_domains.add(kw)

        if any(w in user_text for w in ['महिला', 'औरत', 'बेटी', 'लड़की', 'माता', 'माँ']):
            slots.setdefault('gender', 'female')
            keywords.append('women')
            matched_domains.add('women')
        if 'विधवा' in user_text:
            slots['is_widow'] = True
            slots['marital_status'] = 'widowed'
            keywords.append('women')
            matched_domains.add('women')
        if any(w in user_text for w in ['दिव्यांग', 'विकलांग']):
            slots['is_differently_abled'] = True
            keywords.append('disability')
            matched_domains.add('disability')
        if any(w in user_text for w in ['गर्भवती', 'मातृ']):
            slots['is_pregnant'] = True
            keywords.append('women')
            matched_domains.add('women')
        if any(w in user_text for w in ['वृद्ध', 'बुजुर्ग', 'पेंशन']):
            slots['is_senior'] = True
            keywords.append('pension')
            matched_domains.add('pension')
        if any(w in user_text for w in ['स्वास्थ्य', 'अस्पताल', 'इलाज', 'आयुष्मान', 'बीमा']):
            keywords.append('health')
            matched_domains.add('health')
        if any(w in user_text for w in ['आवास', 'मकान', 'घर']):
            keywords.append('housing')
            matched_domains.add('housing')
        if any(w in user_text for w in ['लोन', 'ऋण', 'कर्ज', 'मुद्रा']):
            keywords.append('loan')
            matched_domains.add('loan')
        if 'फसल' in user_text:
            keywords.append('farmer')
            matched_domains.add('farmer')

        hi_states = {
            'उत्तर प्रदेश': 'Uttar Pradesh', 'यूपी': 'Uttar Pradesh',
            'मध्य प्रदेश': 'Madhya Pradesh', 'बिहार': 'Bihar',
            'राजस्थान': 'Rajasthan', 'गुजरात': 'Gujarat',
            'महाराष्ट्र': 'Maharashtra', 'दिल्ली': 'Delhi',
            'हरियाणा': 'Haryana', 'पंजाब': 'Punjab',
            'कर्नाटक': 'Karnataka', 'तमिलनाडु': 'Tamil Nadu',
            'केरल': 'Kerala', 'पश्चिम बंगाल': 'West Bengal',
            'ओडिशा': 'Odisha', 'तेलंगाना': 'Telangana',
            'आंध्र प्रदेश': 'Andhra Pradesh'
        }
        for hi_st, en_st in hi_states.items():
            if hi_st in user_text:
                slots.setdefault('state', en_st)
                break

    return slots, list(matched_domains), list(set(keywords))


def is_gibberish_or_unrecognized(user_text, slots, domains, keywords):
    """
    Detects nonsense/keyboard-mash/test-garbage inputs (e.g. 'lalalal', 'asdfgh', 'qwerty', 'xxxxxx')
    so the chatbot politely asks for clarification instead of improvising on stale turn context.
    """
    raw = (user_text or "").strip().lower()
    if not raw:
        return True

    # Valid conversational phrases are never gibberish
    valid_conv = {
        "hi", "hello", "hey", "namaste", "namaskar", "pranam", "help", "madad",
        "options", "bye", "alvida", "dhanyawad", "thanks", "thank you", "ok", "okay", "yes", "no"
    }
    if raw in valid_conv or any(g in raw for g in ("namaste", "namaskar", "pranam", "hello", "thank", "dhanyawad", "alvida", "help", "madad")):
        return False

    # Off-topic non-welfare queries (cricket, weather, movies, jokes, etc.)
    off_topic_terms = [
        "cricket", "match", "score", "ipl", "football", "movie", "film", "song",
        "music", "recipe", "weather", "rain today", "temperature", "joke", "meme",
        "bitcoin", "crypto", "stock price", "share market", "girlfriend", "boyfriend",
        "horoscope", "rashifal", "who won", "news today", "capital of"
    ]
    if any(ot in raw for ot in off_topic_terms):
        return True

    # If we matched a real welfare domain, occupation, vulnerability, or state, it's real
    if domains or keywords or slots.get("occupation") or slots.get("is_widow") or slots.get("is_differently_abled") or slots.get("is_pregnant") or slots.get("state") or slots.get("relationship"):
        return False

    # Known specific scheme / DBT triggers
    known_triggers = [
        "npci", "pfms", "dbt", "aadhaar", "aadhar", "bank", "seeding", "ration",
        "kisan", "pmay", "awas", "ayushman", "pmjay", "mudra", "svanidhi", "fasal",
        "pmfby", "kcc", "scholarship", "pension", "widow", "vidhwa", "loan", "scheme",
        "yojana", "yojna", "sarkari", "eligible", "eligibility", "document", "apply",
        "income", "limit", "ews", "lig", "bpl", "apl", "csc", "portal", "subsidy", "benefit", "makan", "ghar", "ilaj"
    ]
    if any(t in raw for t in known_triggers):
        return False

    # Devanagari or non-Latin regional script of reasonable length -> let RAG try
    if re.search(r'[\u0900-\u0D7F]', raw) and len(raw) >= 4:
        return False

    alpha = re.sub(r'[^a-z]', '', raw)
    if len(alpha) < 3:
        return True

    # Repeated character runs (e.g. 'aaaaa', 'xxxxxx')
    if re.search(r'(.)\1{3,}', alpha):
        return True

    # Repeated short syllable/pattern (e.g. 'lalalal', 'hahaha', 'blabla', 'ababab')
    if re.fullmatch(r'(.{1,3})\1{2,}.?', alpha):
        return True

    # No vowels in a long token (e.g. 'bcdfghj', 'qwrtps')
    if len(alpha) >= 4 and not re.search(r'[aeiou]', alpha):
        return True

    # Single token not matching any known welfare term and keyboard-row mash
    tokens = [t for t in re.findall(r'[a-z]+', raw) if len(t) >= 2]
    if len(tokens) == 1:
        tok = tokens[0]
        if tok in ("asdf", "asdfg", "asdfgh", "qwerty", "zxcvb", "test", "testing", "lalala", "lalalal", "blah", "xyz", "abc", "abcdef", "foo", "bar", "random", "nothing", "gibberish"):
            return True
        if len(set(tok)) <= 2 and len(tok) >= 4:
            return True
        # Single unknown word with very low vowel/consonant variety
        if len(tok) >= 5 and len(set(tok)) <= 3:
            return True

    return False


EXPLICIT_LANGUAGE_PATTERNS = [
    ("Hindi", r'\b(?:in|into|to|mein|me)\s+hindi\b|\bhindi\s+(?:mein|me|batao|bataiye|samjhao|translate|please)\b|\bहिंदी\b|\bहिन्दी\b|\btell\s+.*hindi\b'),
    ("Hinglish", r'\b(?:in|into|to|mein|me)\s+hinglish\b|\bhinglish\s+(?:mein|me|batao|bataiye|samjhao|please)\b'),
    ("English", r'\b(?:in|into|to|mein|me)\s+english\b|\benglish\s+(?:mein|me|batao|bataiye|samjhao|translate|please)\b|\bangrezi\b'),
    ("Tamil", r'\b(?:in|into|to)\s+tamil\b|\btamil\s+(?:la|mein|me|sollunga|translate|please)\b|தமிழ்'),
    ("Telugu", r'\b(?:in|into|to)\s+telugu\b|\btelugu\s+(?:lo|mein|me|cheppandi|translate|please)\b|తెలుగు'),
    ("Bengali", r'\b(?:in|into|to)\s+(?:bengali|bangla)\b|\b(?:bengali|bangla)\s+(?:te|mein|me|bolun|translate|please)\b|বাংলা'),
    ("Marathi", r'\b(?:in|into|to)\s+marathi\b|\bmarathi\s+(?:madhe|mein|me|sanga|translate|please)\b|मराठी'),
    ("Gujarati", r'\b(?:in|into|to)\s+gujarati\b|\bgujarati\s+(?:ma|mein|me|translate|please)\b|ગુજરાતી'),
    ("Kannada", r'\b(?:in|into|to)\s+kannada\b|\bkannada\s+(?:alli|dalli|mein|me|helu|translate|please)\b|ಕನ್ನಡ'),
    ("Malayalam", r'\b(?:in|into|to)\s+malayalam\b|\bmalayalam\s+(?:il|mein|me|translate|please)\b|മലയാളം'),
    ("Punjabi", r'\b(?:in|into|to)\s+punjabi\b|\bpunjabi\s+(?:vich|mein|me|translate|please)\b|ਪੰਜਾਬੀ'),
    ("Odia", r'\b(?:in|into|to)\s+(?:odia|oriya)\b|ଓଡ଼ିଆ'),
    ("Assamese", r'\b(?:in|into|to)\s+assamese\b|অসমীয়া'),
    ("Urdu", r'\b(?:in|into|to)\s+urdu\b|\burdu\s+(?:mein|me|batao|translate|please)\b|اردو'),
]


def detect_requested_language(user_text):
    """
    Detects when a citizen explicitly asks for the answer in a specific language
    (e.g. 'PM-KISAN eligibility tell in Hindi', 'tamil la sollunga', 'in Marathi').
    Returns the language name (e.g. 'Hindi', 'Tamil') or None.
    """
    text = (user_text or "").lower()
    for lang_name, pat in EXPLICIT_LANGUAGE_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            return lang_name
    return None


# Lightweight TTL response cache (Upstash Redis across Vercel instances + in-memory fallback)
_CHAT_CACHE = {}
_CHAT_CACHE_MAX = 256
_CHAT_CACHE_TTL_SEC = 900  # 15 minutes


def _get_upstash_config():
    url = (os.getenv("UPSTASH_REDIS_REST_URL") or "").rstrip("/")
    token = os.getenv("UPSTASH_REDIS_REST_TOKEN") or ""
    if url and token:
        return url, token
    return None, None


def _chat_cache_key(raw_message, reply_lang, slots):
    norm_msg = re.sub(r'\s+', ' ', (raw_message or '').strip().lower())
    sig = f"{norm_msg}|{reply_lang}|{slots.get('state', '')}|{slots.get('occupation', '')}|{slots.get('caste', '')}|{slots.get('age', '')}|{slots.get('relationship', '')}"
    return "saral:chat:" + hashlib.sha256(sig.encode('utf-8')).hexdigest()


def _get_cached_chat_reply(key):
    # 1. Cross-instance Upstash Redis lookup (production Vercel)
    r_url, r_token = _get_upstash_config()
    if r_url and r_token:
        try:
            res = requests.post(
                f"{r_url}/get/{key}",
                headers={"Authorization": f"Bearer {r_token}"},
                timeout=1.5
            )
            if res.status_code == 200:
                val = res.json().get("result")
                if isinstance(val, str) and val:
                    return val
        except Exception:
            pass

    # 2. Local in-memory fallback
    entry = _CHAT_CACHE.get(key)
    if not entry:
        return None
    ts, reply_text = entry
    if time.time() - ts > _CHAT_CACHE_TTL_SEC:
        _CHAT_CACHE.pop(key, None)
        return None
    return reply_text


def _set_cached_chat_reply(key, reply_text):
    if not reply_text:
        return

    # 1. Store in Upstash Redis with 15-min TTL when configured
    r_url, r_token = _get_upstash_config()
    if r_url and r_token:
        try:
            requests.post(
                r_url,
                headers={"Authorization": f"Bearer {r_token}", "Content-Type": "application/json"},
                json=["SET", key, reply_text, "EX", str(_CHAT_CACHE_TTL_SEC)],
                timeout=1.5
            )
        except Exception:
            pass

    # 2. Always populate local bounded in-memory cache as fast L1 fallback
    if len(_CHAT_CACHE) >= _CHAT_CACHE_MAX:
        oldest_key = min(_CHAT_CACHE, key=lambda k: _CHAT_CACHE[k][0])
        _CHAT_CACHE.pop(oldest_key, None)
    _CHAT_CACHE[key] = (time.time(), reply_text)


def detect_query_language(user_text, ui_lang=None, preferred_lang=None):
    """
    Determines the best reply language:
    1. Explicit user request inside the message ('tell in Hindi', 'in Tamil', etc.) always wins.
    2. Explicit chat-header language dropdown preference ('Hindi', 'Tamil', etc.).
    3. Native script in the user's message (Devanagari, Tamil, Telugu, Bengali, etc.).
    4. Hinglish markers in the message.
    5. Active UI language ('hi') when user types short scheme keywords in English.
    6. Default: 'English'.
    """
    explicit = detect_requested_language(user_text)
    if explicit:
        return explicit

    if preferred_lang and preferred_lang.lower() not in ("auto", ""):
        return preferred_lang

    raw = user_text or ""
    if re.search(r'[\u0900-\u097F]', raw):
        return "Hindi"
    if re.search(r'[\u0B80-\u0BFF]', raw):
        return "Tamil"
    if re.search(r'[\u0C00-\u0C7F]', raw):
        return "Telugu"
    if re.search(r'[\u0980-\u09FF]', raw):
        return "Bengali"
    if re.search(r'[\u0A80-\u0AFF]', raw):
        return "Gujarati"
    if re.search(r'[\u0C80-\u0CFF]', raw):
        return "Kannada"
    if re.search(r'[\u0D00-\u0D7F]', raw):
        return "Malayalam"
    if re.search(r'[\u0A00-\u0A7F]', raw):
        return "Punjabi"
    if re.search(r'[\u0B00-\u0B7F]', raw):
        return "Odia"

    hinglish_markers = {
        "kya", "hai", "hain", "ke", "ki", "ka", "ko", "se", "mein", "liye", "mera",
        "meri", "mere", "aapki", "milegi", "milega", "batao", "chahiye", "kaise",
        "saal", "vidhwa", "vriddha", "kisan", "sarkari", "yojana", "madad", "nahi", "haan"
    }
    words = set(re.findall(r'[a-z]+', raw.lower()))
    if len(words & hinglish_markers) >= 2:
        return "Hinglish"

    if ui_lang == "hi":
        return "Hindi"

    return "English"


def retrieve_grounded_schemes(keywords, slots, raw_message="", limit=4):
    """
    Queries local SQLite FTS5 database using BM25 ranking to retrieve top matching
    scheme rulebooks. Prioritizes flagship scheme aliases and official non-generic URLs.
    """
    try:
        con = get_db_connection()
        cur = con.cursor()
        msg_lower = (raw_message or "").lower()

        # 0. Direct exact-intent flagship scheme lookups (fixes hyphen/acronym mismatches)
        title_patterns = []
        if any(k in msg_lower for k in ("pm-kisan", "pm kisan", "pmkisan", "kisan samman")):
            title_patterns.append("%PM Kisan Samman Nidhi%")
        if any(k in msg_lower for k in ("pmay", "pm awas", "awas yojana")):
            if "urban" in msg_lower or "shehri" in msg_lower or "ews" in msg_lower or "lig" in msg_lower:
                title_patterns.append("%PM Awas Yojana Urban%")
            elif "gramin" in msg_lower or "rural" in msg_lower or "village" in msg_lower or "gaav" in msg_lower:
                title_patterns.append("%Awas Yojana Gramin%")
            else:
                title_patterns.extend(["%PM Awas Yojana Urban%", "%Awas Yojana Gramin%"])
        if any(k in msg_lower for k in ("ayushman", "pmjay", "pm-jay", "jan arogya")):
            title_patterns.append("%Ayushman Bharat%")
        if any(k in msg_lower for k in ("mudra", "pmmy")):
            title_patterns.append("%Mudra Yojana%")
        if any(k in msg_lower for k in ("vidhwa", "widow")) and "pension" in msg_lower:
            title_patterns.append("%Indira Gandhi National Widow Pension%")
        if any(k in msg_lower for k in ("old age", "vriddha", "buddhe", "senior citizen")) and "pension" in msg_lower:
            title_patterns.append("%Indira Gandhi National Old Age Pension%")
        elif (slots.get("age") and int(slots["age"]) >= 60) and "pension" in msg_lower:
            title_patterns.append("%Indira Gandhi National Old Age Pension%")

        direct_results = []
        seen_ids = set()
        for pat in title_patterns:
            cur.execute("""
                SELECT * FROM schemes
                WHERE is_active = 1 AND title LIKE ?
                ORDER BY
                    CASE WHEN ? = 1 AND (title LIKE '% - %' OR title LIKE '%-Tamil%' OR title LIKE '%Sikkim%') THEN 1 ELSE 0 END ASC,
                    CASE WHEN application_url NOT LIKE '%myscheme.gov.in%' AND application_url != '' THEN 0 ELSE 1 END ASC,
                    id ASC
                LIMIT 3
            """, (pat, 0 if slots.get("state") else 1))
            for r in cur.fetchall():
                d = row_to_dict(r)
                sid = d.get("id")
                if sid not in seen_ids:
                    seen_ids.add(sid)
                    direct_results.append(d)

        if len(direct_results) >= limit:
            return direct_results[:limit]

        # 1. Primary FTS5 search with BM25 ranking
        terms = []
        if keywords:
            clean_kws = []
            for k in keywords:
                clean_k = re.sub(r"[^\w\s]", "", k).strip()
                if clean_k and clean_k not in ("women",):  # avoid drowning widow pension in generic 'women'
                    clean_kws.append(f'"{clean_k}"')
            if clean_kws:
                terms.append(f"({' OR '.join(clean_kws)})")

        if slots.get("state"):
            terms.append(f'"{slots["state"]}"')

        if terms:
            fts_query = " AND ".join(terms)
            try:
                cur.execute("""
                    SELECT s.* FROM schemes s
                    JOIN schemes_fts f ON s.id = f.rowid
                    WHERE s.is_active = 1 AND schemes_fts MATCH ?
                    ORDER BY bm25(schemes_fts) ASC,
                             CASE WHEN s.application_url NOT LIKE '%myscheme.gov.in%' AND s.application_url != '' THEN 0 ELSE 1 END
                    LIMIT ?
                """, (fts_query, limit + 3))
                for r in cur.fetchall():
                    d = row_to_dict(r)
                    if d.get("id") not in seen_ids:
                        seen_ids.add(d.get("id"))
                        direct_results.append(d)
                if direct_results:
                    return direct_results[:limit]
            except Exception:
                pass

        # 2. Secondary FTS5 search: meaningful words from raw message (excluding question/filler words)
        if raw_message:
            words = [w.strip() for w in re.findall(r'[a-zA-Z]{3,}', raw_message.lower())]
            stop_words = {
                "the", "and", "for", "are", "with", "from", "how", "what", "where", "which",
                "want", "need", "can", "tell", "exact", "annual", "limit", "documents", "does",
                "have", "that", "this", "about", "please", "give", "show", "eligibility", "eligible",
                "scheme", "schemes", "yojana", "meri", "mera", "mere", "hai", "hain", "milegi", "milega",
                "kya", "saal", "govt", "government", "india", "indian"
            }
            filtered_words = [f'"{w}"' for w in words if w not in stop_words][:5]
            if filtered_words:
                try:
                    fts_query2 = " OR ".join(filtered_words)
                    cur.execute("""
                        SELECT s.* FROM schemes s
                        JOIN schemes_fts f ON s.id = f.rowid
                        WHERE s.is_active = 1 AND schemes_fts MATCH ?
                        ORDER BY bm25(schemes_fts) ASC
                        LIMIT ?
                    """, (fts_query2, limit + 2))
                    for r in cur.fetchall():
                        d = row_to_dict(r)
                        if d.get("id") not in seen_ids:
                            seen_ids.add(d.get("id"))
                            direct_results.append(d)
                    if direct_results:
                        return direct_results[:limit]
                except Exception:
                    pass

        if direct_results:
            return direct_results[:limit]

        # 3. Return empty rather than irrelevant arbitrary schemes
        return []
    except Exception:
        return []


<<<<<<< HEAD
def call_gemini_rag(user_message, schemes, slots, history=None, lang="auto"):
=======
def call_gemini_rag(user_message, schemes, slots, history=None, ui_lang=None, preferred_lang=None):
>>>>>>> 31682242a0ecad5344cfb93d811f6ffa1f2384d7
    """
    Synthesizes a grounded, empathetic vernacular response using Gemini 3.5 Flash Lite
    with multi-turn conversational memory and SQLite FTS5 grounded context.
    """
    api_key = get_api_key()
    if not api_key:
        return None

    model_name = get_model_name()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

    # Build context from retrieved scheme rulebooks
    context_lines = []
    for s in schemes:
        elig = s.get("eligibility", {})
        crit = ", ".join(elig.get("criteria", [])) if isinstance(elig.get("criteria"), list) else str(elig)
        context_lines.append(
            f"- Scheme: {s.get('title')}\n"
            f"  Ministry: {s.get('ministry')}\n"
            f"  Category: {s.get('category')}\n"
            f"  Benefits: {s.get('benefits')}\n"
            f"  Official Portal: {s.get('application_url')}\n"
            f"  Eligibility: {crit[:250]}\n"
        )
    context_str = "\n".join(context_lines)

    subject_note = ""
    if slots.get("target_subject"):
        subject_note = (
            f"\n8. The citizen is inquiring on behalf of their {slots['target_subject']} "
            f"(Relationship: {slots.get('relationship', 'relative')}, Gender: {slots.get('gender', 'unspecified')}). "
            f"Tailor all explanations, pronouns, and eligibility advice specifically for their {slots['target_subject']}."
        )

<<<<<<< HEAD
    lang_note = ""
    if lang == "hi" or any('\u0900' <= ch <= '\u097F' for ch in user_message):
        lang_note = "\n9. IMPORTANT: Respond in clear, warm, simple Devanagari Hindi (सरल हिंदी) with bullet points."
=======
    reply_lang = detect_query_language(user_message, ui_lang=ui_lang, preferred_lang=preferred_lang)
    explicit_lang = detect_requested_language(user_message) or (preferred_lang if preferred_lang and preferred_lang.lower() not in ("auto", "") else None)
    if explicit_lang:
        lang_directive = (
            f"The citizen explicitly requested the answer in {explicit_lang}. "
            f"Respond ENTIRELY in warm, simple, everyday {explicit_lang} "
            f"(use its native script, or natural Roman script if they requested Hinglish). "
            f"Keep official portal URLs and scheme names accurate."
        )
    elif reply_lang == "Hindi":
        lang_directive = (
            "Respond in warm, simple, everyday Hindi (Devanagari script) that a common citizen easily understands. "
            "Avoid stiff bureaucratic Sanskrit words."
        )
    elif reply_lang == "Hinglish":
        lang_directive = "Respond naturally in warm, friendly Hinglish (Hindi written in English letters) matching the citizen's tone."
    elif reply_lang != "English":
        lang_directive = f"Respond in warm, simple, everyday {reply_lang} using its native script. Keep official portal URLs accurate."
    else:
        lang_directive = (
            "Respond in clear, simple, warm Indian English (use ₹, lakh/crore, and familiar Indian terms like Aadhaar, bank passbook, Jan Seva Kendra). "
            "If the citizen asks for Hindi, Hinglish, or ANY Indian language, "
            "ALWAYS switch immediately and answer in that language - never refuse to switch languages."
        )
>>>>>>> 31682242a0ecad5344cfb93d811f6ffa1f2384d7

    system_instructions = (
        "You are 'Saral Niti Sahayak', a warm, multilingual, inclusive government welfare scheme assistant for Indian citizens.\n"
        "You fluently understand and respond in English, Hindi, Hinglish, Tamil, Telugu, Bengali, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Odia, Assamese, and Urdu.\n"
        "Guidelines:\n"
        f"1. LANGUAGE: {lang_directive}\n"
        "2. Base your response strictly on the provided OFFICIAL SCHEME CONTEXT below. Never hallucinate eligibility or promise guaranteed approvals.\n"
<<<<<<< HEAD
        "3. Translate bureaucratic jargon into warm, conversational, easy-to-understand explanations.\n"
        "4. If a scheme does not fit their situation, kindly explain why and point them to an eligible alternative.\n"
        "5. Always cite the official application portal URL.\n"
        "6. Keep responses concise, structured with bullet points, and under 150 words.\n"
        "7. If the citizen asks about DBT payment failures, rejection, or bank issues, explain Aadhaar-NPCI mapper seeding (*99*99*1#) and name matching between Aadhaar and bank passbook."
        f"{subject_note}{lang_note}\n\n"
=======
        "3. NEVER say you can only respond in English. ALWAYS adapt to the language the citizen wants.\n"
        "4. If the citizen sends gibberish, nonsense, or something unrelated to government schemes, DO NOT recommend random schemes or mention any previous family member - politely ask them to clarify what scheme or help they need.\n"
        "5. Translate bureaucratic jargon into warm, conversational, easy-to-understand explanations.\n"
        "6. Always cite the official application portal URL from the context.\n"
        "7. Keep responses concise, structured with simple bullet points, and under 150 words. Do not use excessive markdown formatting.\n"
        "8. If the citizen asks about DBT payment failures, rejection, or bank issues, explain Aadhaar-NPCI mapper seeding (*99*99*1#) and name matching between Aadhaar and bank passbook."
        f"{subject_note}\n\n"
>>>>>>> 31682242a0ecad5344cfb93d811f6ffa1f2384d7
        f"OFFICIAL SCHEMES CONTEXT:\n{context_str}"
    )

    # Multi-turn conversation contents assembly
    contents = []
    if history and isinstance(history, list):
        for turn in history[-6:]:
            if isinstance(turn, dict):
                r = "user" if turn.get("role") == "user" else "model"
                c = (turn.get("content") or "").strip()
                if c:
                    contents.append({"role": r, "parts": [{"text": c[:500]}]})

    # Ensure clean strict alternation required by Gemini API
    clean_contents = []
    last_role = None
    for item in contents:
        if item["role"] != last_role:
            clean_contents.append(item)
            last_role = item["role"]
        else:
            clean_contents[-1]["parts"][0]["text"] += "\n" + item["parts"][0]["text"]

    # Append current citizen message
    if clean_contents and clean_contents[-1]["role"] == "user":
        clean_contents[-1]["parts"][0]["text"] += "\n" + user_message
    else:
        clean_contents.append({"role": "user", "parts": [{"text": user_message}]})

    # Primary: systemInstruction schema
    payload = {
        "systemInstruction": {
            "parts": [{"text": system_instructions}]
        },
        "contents": clean_contents,
        "generationConfig": {
            "temperature": 0.25,
            "maxOutputTokens": 900
        }
    }

    primary_model = get_model_name()
    fallback_model = "gemini-3.1-flash-lite"
    models_to_try = [primary_model]
    if primary_model != fallback_model:
        models_to_try.append(fallback_model)

    for idx, model_name in enumerate(models_to_try):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            res = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=8
            )
            if res.status_code == 200:
                res_json = res.json()
                cand = res_json.get("candidates", [{}])[0]
                parts = cand.get("content", {}).get("parts", [{}])
                if parts and parts[0].get("text"):
                    return parts[0].get("text").strip()
            if res.status_code in (429, 503) and idx < len(models_to_try) - 1:
                continue

            # Fallback to combined prompt if model rejects systemInstruction
            combined_prompt = f"{system_instructions}\n\nCITIZEN MESSAGE: {user_message}\n\nASSISTANT RESPONSE:"
            res_fb = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": combined_prompt}]}],
                    "generationConfig": {"temperature": 0.25, "maxOutputTokens": 900}
                },
                timeout=8
            )
            if res_fb.status_code == 200:
                res_json = res_fb.json()
                return res_json.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
            if res_fb.status_code in (429, 503) and idx < len(models_to_try) - 1:
                continue
        except Exception:
            break

    return None


def format_scheme_entry(scheme):
    """Formats an individual scheme into clear, actionable Markdown."""
    title = scheme.get("title", "Government Scheme")
    ministry = scheme.get("ministry") or "Government of India"
    benefits = scheme.get("benefits") or "Welfare and financial assistance."
    portal = scheme.get("application_url") or "https://www.myscheme.gov.in"
    category = (scheme.get("category") or "General").capitalize()

    elig = scheme.get("eligibility") or {}
    elig_points = []
    if elig.get("min_age") is not None or elig.get("max_age") is not None:
        elig_points.append(f"Age {elig.get('min_age', 0)}–{elig.get('max_age', 'No upper limit')} yrs")
    if elig.get("income_limit"):
        elig_points.append(f"Income cap ₹{int(elig['income_limit']):,}/yr")
    if elig.get("gender") and elig.get("gender") not in ("all", "any"):
        elig_points.append(f"{elig['gender'].capitalize()} only")
    if elig.get("caste") and isinstance(elig.get("caste"), list) and "all" not in elig.get("caste"):
        elig_points.append(f"Reserved: {', '.join(elig['caste']).upper()}")
    if elig.get("occupation") and isinstance(elig.get("occupation"), list) and "all" not in elig.get("occupation"):
        elig_points.append(f"Target: {', '.join(elig['occupation']).capitalize()}")

    elig_line = f"  • **Eligibility Criteria:** {'; '.join(elig_points)}\n" if elig_points else ""

    return (
        f"🏛 **{title}** ({ministry})\n"
        f"  • **Category:** {category}\n"
        f"  • **Primary Benefits:** {benefits[:240]}\n"
        f"{elig_line}"
        f"  • **Official Portal:** {portal}"
    )


def fallback_deterministic_reply(user_message, schemes, domains, slots, lang="auto"):
    """
    Comprehensive, high-utility rulebook reply engine when Gemini is offline,
    unconfigured, or global rate limit (13 RPM) is reached.
    Delivers grounded, actionable citizen assistance directly from official records.
    """
    msg = user_message.lower().strip()
    is_hi = (lang == "hi") or any('\u0900' <= ch <= '\u097F' for ch in user_message)

    if is_hi:
        if any(k in msg for k in ["npci", "bank seeding", "dbt", "pfms", "आधार", "बैंक", "डीबीटी"]):
            return (
                "लगभग 68% DBT भुगतान आधार-बैंक NPCI मैपर की समस्या के कारण रुकते हैं:\n"
                "1. **सीडिंग जांचें:** अपने पंजीकृत मोबाइल से *99*99*1# डायल करें या myaadhaar.uidai.gov.in पर देखें।\n"
                "2. **नाम मिलान:** आधार कार्ड और बैंक पासबुक में आपका नाम एक जैसा होना चाहिए।\n"
                "3. **DBT फॉर्म:** यदि लिंक नहीं है, तो अपनी बैंक शाखा में Annexure-I (DBT Mandate) फॉर्म जमा करें।"
            )
        if any(k in msg for k in ["फसल बीमा", "pmfby", "fasal bima", "crop insurance", "फसल"]):
            return (
                "**प्रधानमंत्री फसल बीमा योजना (PMFBY)** प्राकृतिक आपदाओं से फसल नुकसान पर सुरक्षा देती है:\n\n"
                "• **कम प्रीमियम:** खरीफ फसल पर मात्र 2%, रबी पर 1.5% और बागवानी फसलों पर 5%।\n"
                "• **72 घंटे में सूचना:** ओलावृष्टि या जलभराव से नुकसान होने पर 72 घंटे के अंदर Crop Insurance App या टोल-फ्री **14447** पर सूचित करें।\n"
                "• **आधिकारिक पोर्टल:** https://pmfby.gov.in"
            )
        if any(k in msg for k in ["किसान", "pm kisan", "pm-kisan", "kisan", "खेती"]):
            return (
                "किसानों के लिए प्रमुख सरकारी योजनाएं:\n"
                "1. **PM-KISAN:** पात्र किसान परिवारों को ₹6,000 प्रति वर्ष (3 किस्तों में ₹2,000) सीधे बैंक खाते में। (https://pmkisan.gov.in)\n"
                "2. **प्रधानमंत्री फसल बीमा योजना (PMFBY):** सूखा, बाढ़ या ओलावृष्टि से फसल नुकसान का बीमा।\n"
                "3. **किसान क्रेडिट कार्ड (KCC):** खेती के लिए कम ब्याज दर पर ऋण सुविधा।"
            )
        if any(k in msg for k in ["आयुष्मान", "स्वास्थ्य", "अस्पताल", "इलाज", "ayushman", "health"]):
            return (
                "**आयुष्मान भारत (PM-JAY)** के तहत पात्र परिवारों को प्रति वर्ष **₹5 लाख तक का मुफ्त इलाज** सूचीबद्ध अस्पतालों में मिलता है।\n"
                "• अस्पताल में भर्ती, दवाइयां और जांचें पूरी तरह कैशलेस हैं।\n"
                "• **आधिकारिक पोर्टल:** https://beneficiary.nha.gov.in"
            )
        if any(k in msg for k in ["छात्रवृत्ति", "पढ़ाई", "शिक्षा", "scholarship", "student"]):
            return (
                "छात्रों के लिए प्रमुख छात्रवृत्ति योजनाएं:\n"
                "1. **National Scholarship Portal (NSP):** केंद्रीय और UGC छात्रवृत्तियां\n"
                "2. **पोस्ट-मैट्रिक छात्रवृत्ति:** SC/ST/OBC और अल्पसंख्यक छात्रों के लिए\n"
                "3. **PM यशस्वी योजना:** मेधावी छात्रों के लिए वित्तीय सहायता\n"
                "• **आधिकारिक पोर्टल:** https://scholarships.gov.in"
            )
        if any(k in msg for k in ["आवास", "मकान", "घर", "awas", "housing"]):
            return (
                "**प्रधानमंत्री आवास योजना (PMAY)** पक्का घर बनाने के लिए आर्थिक सहायता देती है:\n\n"
                "• **PMAY-ग्रामीण:** मैदानी क्षेत्रों में ₹1,20,000 और पहाड़ी क्षेत्रों में ₹1,30,000 की सहायता + मनरेगा से 90 दिनों की मजदूरी।\n"
                "• **PMAY-शहरी:** होम लोन ब्याज पर ₹2.67 लाख तक की सब्सिडी।\n"
                "• **आधिकारिक पोर्टल:** https://pmayg.nic.in"
            )
        if any(k in msg for k in ["लोन", "ऋण", "कर्ज", "मुद्रा", "mudra", "loan"]):
            return (
                "बिना गारंटी के सरकारी ऋण योजनाएं:\n"
                "1. **प्रधानमंत्री मुद्रा योजना (PMMY):** छोटे व्यवसाय के लिए ₹50,000 (शिशु), ₹5 लाख (किशोर) और ₹10 लाख (तरुण) तक का लोन।\n"
                "2. **PM स्वनिधि (स्ट्रीट वेंडर्स):** रेहड़ी-पटरी वालों के लिए ₹10,000 से ₹50,000 तक कार्यशील पूंजी।\n"
                "• **आधिकारिक पोर्टल:** https://www.mudra.org.in"
            )
        if any(k in msg for k in ["महिला", "बेटी", "विधवा", "women", "mahila"]):
            return (
                "महिलाओं के लिए प्रमुख कल्याणकारी योजनाएं:\n"
                "1. **प्रधानमंत्री मातृ वंदना योजना:** गर्भवती महिलाओं को ₹5,000 की आर्थिक सहायता\n"
                "2. **उज्ज्वला योजना:** ग्रामीण परिवारों को मुफ्त LPG गैस कनेक्शन\n"
                "3. **बेटी बचाओ बेटी पढ़ाओ / सुकन्या समृद्धि योजना**"
            )
        if any(k in msg for k in ["पेंशन", "वृद्धा", "बुजुर्ग", "pension", "elderly"]):
            return (
                "वरिष्ठ नागरिकों और पेंशन के लिए प्रमुख योजनाएं:\n"
                "1. **इंदिरा गांधी राष्ट्रीय वृद्धावस्था पेंशन योजना (IGNOAPS)**\n"
                "2. **अटल पेंशन योजना (APY):** 60 वर्ष के बाद ₹1,000 से ₹5,000 मासिक पेंशन\n"
                "• **आधिकारिक पोर्टल:** https://nsap.nic.in"
            )
        if any(k in msg for k in ["नमस्ते", "नमस्कार", "hello", "hi", "मदद", "help"]):
            return (
                "नमस्ते! 🙏 मैं **सरल नीति सहायक** हूँ। आप मुझसे हिंदी, Hinglish या English में सरकारी योजनाओं के बारे में पूछ सकते हैं।\n"
                "जैसे: 'किसान योजनाएं', 'SC छात्रवृत्ति', 'आयुष्मान भारत कार्ड' या 'PM आवास योजना'।"
            )

    # Priority 1: Direct Specific Keywords (Must preserve exact test matching strings)
    # A. DBT Failures & Bank Seeding
    if any(k in msg for k in ["npci", "bank seeding", "dbt fail", "dbt reject", "pfms", "account mismatch", "seeding"]):
        return (
            "Over 68% of DBT failures happen due to Aadhaar-Bank NPCI mapper issues:\n"
            "1. **Check Seeding Status:** Dial *99*99*1# on your registered mobile or check on myaadhaar.uidai.gov.in.\n"
            "2. **Name Mismatch:** Your Aadhaar name and Bank Passbook name must match closely to pass PFMS automated clearing.\n"
            "3. **Submit Annexure-I:** If unseeded, submit the DBT Mandate form to your home bank branch."
        )

    # B. Agriculture & Farmers (PM-KISAN, PMFBY, KCC)
    if "pm kisan" in msg or "pm-kisan" in msg or "pmkisan" in msg:
        return (
            "PM-KISAN gives ₹6,000/year to eligible landholder farmer families in 3 installments of ₹2,000. "
            "You can apply directly at the official portal: https://pmkisan.gov.in"
        )

    if any(k in msg for k in ["fasal bima", "crop insurance", "pmfby", "crop damage", "fasal nuksan"]):
        return (
            "**Pradhan Mantri Fasal Bima Yojana (PMFBY)** provides comprehensive crop loss insurance:\n\n"
            "• **Coverage:** Non-preventable natural risks (drought, flood, unseasonal rain, pests) from pre-sowing to post-harvest.\n"
            "• **Low Premium:** Only 2% for Kharif crops, 1.5% for Rabi crops, and 5% for commercial/horticultural crops.\n"
            "• **72-Hour Claim Window:** In case of localized crop damage (e.g. hailstorm, waterlogging), you **must report within 72 hours** on the Crop Insurance App or call toll-free **14447**.\n"
            "• **Official Portal:** https://pmfby.gov.in"
        )

    # B2. Pension + Senior Citizens / Farmers / Widows
    if any(k in msg for k in ["pension", "vriddha", "widow", "vidhwa", "old age", "maan dhan", "maandhan"]):
        if any(k in msg for k in ["farmer", "kisan", "vivasayi", "rythu", "shetkari", "raitha"]):
            return (
                "Here are verified **pension & farmer support** schemes:\n"
                "1. **PM Kisan Maan Dhan Yojana** - ₹3,000/month assured pension after age 60 for small & marginal farmers. Portal: https://pmkmy.gov.in\n"
                "2. **Indira Gandhi National Old Age Pension** - Monthly pension for eligible BPL senior citizens aged 60+. Portal: https://nsap.nic.in\n"
                "3. **PM-KISAN Samman Nidhi** - ₹6,000/year income support in 3 installments. Portal: https://pmkisan.gov.in"
            )
        if any(k in msg for k in ["widow", "vidhwa"]):
            return (
                "**Indira Gandhi National Widow Pension Scheme (IGNWPS)** supports eligible BPL widows:\n"
                "• **Who qualifies:** Widows aged 40–79 years belonging to BPL households (state rules may vary).\n"
                "• **Benefit:** Monthly pension directly to the bank account.\n"
                "• **Official Portal:** https://nsap.nic.in"
            )

    if "farmer" in msg or "kisan" in msg:
        return (
            "Here are verified government schemes for farmers:\n"
            "1. PM-KISAN - ₹6,000/year income support directly via DBT\n"
            "2. Pradhan Mantri Fasal Bima Yojana (PMFBY) - Comprehensive crop damage insurance\n"
            "3. Kisan Credit Card (KCC) - Low-interest institutional agriculture credit"
        )

    # C. Health & Medical (Ayushman Bharat / PM-JAY)
    if "ayushman" in msg or "pmjay" in msg:
        return (
            "Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (PM-JAY) provides health coverage of up to ₹5 lakh per family per year "
            "for secondary and tertiary care hospitalization across impaneled hospitals nationwide."
        )

    if "health" in msg or "hospital" in msg:
        return (
            "Here are key health welfare schemes:\n"
            "1. Ayushman Bharat (PM-JAY) - Free hospitalization coverage up to ₹5 lakh\n"
            "2. Janani Suraksha Yojana - Safe motherhood and institutional delivery incentive\n"
            "3. Pradhan Mantri Bhartiya Janaushadhi Pariyojana - Affordable generic medicines"
        )

    # D. Scholarships & Students
    if "scholarship" in msg or "scholar" in msg or "chhatravritti" in msg:
        return (
            "Here are verified scholarship schemes available:\n"
            "1. National Scholarship Portal (NSP) - Central and UGC schemes\n"
            "2. Post-Matric Scholarships for SC/ST/OBC students\n"
            "3. PM Yashasvi Scheme for meritorious students\n"
            "You can verify and apply directly at https://scholarships.gov.in"
        )

    # E. Loans & Micro-Credit (Mudra, SVANidhi)
    if any(k in msg for k in ["mudra", "business loan", "svanidhi", "karz", "rin", "vendor loan", "loan"]):
        return (
            "Here are verified collateral-free institutional credit initiatives:\n"
            "1. **Pradhan Mantri MUDRA Yojana (PMMY):** Non-agricultural micro/small business loans across 3 categories:\n"
            "   • *Shishu:* Loans up to ₹50,000 (starting a new trade)\n"
            "   • *Kishore:* Loans ₹50,000 to ₹5,00,000\n"
            "   • *Tarun:* Loans ₹5,00,000 to ₹10,00,000 (scaling up)\n"
            "   • *Guarantee:* Zero collateral security required.\n"
            "2. **PM SVANidhi (Street Vendors):** Collateral-free working capital loan of ₹10,000 (1st tranche), ₹20,000 (2nd tranche), and ₹50,000 (3rd tranche) with a 7% interest subsidy on digital repayments.\n"
            "• **Official Portals:** https://www.mudra.org.in | https://pmsvanidhi.mohua.gov.in"
        )

    # F. Housing & Shelter (PMAY Urban vs Gramin)
    if any(k in msg for k in ["housing", "makan", "ghar", "awas", "pm awas", "kutcha", "pmay"]):
        if any(k in msg for k in ["urban", "shehri", "ews", "lig", "city", "town", "flat"]):
            return (
                "**Pradhan Mantri Awas Yojana – Urban (PMAY-U)** helps urban families buy or build a pucca house:\n\n"
                "• **Annual Income Limits:** EWS up to **₹3,00,000/yr**, LIG ₹3,00,001 to **₹6,00,000/yr**.\n"
                "• **Key Benefit:** Interest subsidy up to ₹2.67 lakh on home loans / housing assistance (exact terms depend on active vertical & state).\n"
                "• **Common Documents:** Aadhaar Card, Income Certificate, Bank Passbook, Affidavit that family owns no pucca house in India, and Address Proof.\n"
                "• **Official Portal:** https://pmaymis.gov.in"
            )
        return (
            "**Pradhan Mantri Awas Yojana (PMAY)** provides financial assistance for pucca house construction:\n\n"
            "• **PMAY-Gramin (Rural):** Direct financial assistance of ₹1,20,000 in plains and ₹1,30,000 in hilly/difficult regions, plus 90 days of MGNREGS wage labor support. Official portal: https://pmayg.nic.in\n"
            "• **PMAY-Urban:** Assistance for EWS (income up to ₹3 lakh/yr) and LIG (₹3–6 lakh/yr) families. Official portal: https://pmaymis.gov.in\n"
            "• **Eligibility:** Household must not own a pucca house anywhere in India."
        )

    # G. Women & Child Welfare
    if "women" in msg or "mahila" in msg or "maternity" in msg:
        return (
            "Here are major welfare initiatives dedicated for women:\n"
            "1. Pradhan Mantri Matru Vandana Yojana - Maternity cash benefits\n"
            "2. Ujjwala Yojana - Free LPG connections for rural households\n"
            "3. Beti Bachao Beti Padhao - Girl child education & protection"
        )

    # H. Greetings & Help
    if any(k in msg for k in ["hello", "hi", "namaste", "namaskar", "pranam"]):
        return (
            "Namaste! 🙏 I am Saral Niti Sahayak. I can help you find and understand central and state government schemes. "
            "Try asking: 'schemes for farmers', 'scholarship for SC student', or 'how to get a health card'."
        )

    if msg in ("help", "madad", "options"):
        return (
            "You can ask me questions in English or Hindi, such as:\n"
            "• Schemes for farmers in UP\n"
            "• Scholarship for 12th pass students\n"
            "• What is PM Kisan benefit?\n"
            "• Health coverage under Ayushman Bharat"
        )

    if any(k in msg for k in ["bye", "alvida", "dhanyawad", "thank"]):
        return "Thank you for using Saral Niti! We are dedicated to transparent citizen welfare. Jai Hind! 🇮🇳"

    # Priority 2: Dynamic Multi-Scheme Matching using retrieved SQLite FTS5 database
    if schemes:
        slot_tags = []
        if slots.get("state"):
            slot_tags.append(slots["state"])
        if slots.get("gender"):
            slot_tags.append(slots["gender"].capitalize())
        if slots.get("age"):
            slot_tags.append(f"Age {slots['age']}")
        if slots.get("caste"):
            slot_tags.append(slots["caste"].upper())

        header = "Based on your query, here are verified government schemes from official records:\n\n"
        if slot_tags:
            header = f"Verified government schemes tailored for your profile (**{', '.join(slot_tags)}**):\n\n"

        scheme_blocks = [format_scheme_entry(s) for s in schemes[:3]]
        reply = header + "\n\n".join(scheme_blocks) + (
            "\n\n💡 **Citizen Tip:** Use our **Pre-Flight Audit** tab before applying to verify that your "
            "Aadhaar name and Bank Passbook match perfectly, preventing DBT payment holds."
        )
        return reply

    return (
        "I couldn't find a direct scheme matching that description. "
        "Try asking about schemes by category (e.g., 'farmers', 'women', 'scholarships', 'loans') or type 'help'."
    )


def generate_grounded_response(raw_message, history=None, active_persona=None, lang="auto"):
    """
    Modular core RAG generation function.
    Can be called directly by the REST API, WhatsApp webhook, or voice handlers.
    """
    history = history or []
    sanitized_history = []
    if isinstance(history, list):
        for item in history[-6:]:
            if isinstance(item, dict):
                role = item.get("role")
                content = item.get("content")
                if role in ("user", "model", "assistant") and isinstance(content, str):
                    normalized_role = "user" if role == "user" else "model"
                    sanitized_history.append({
                        "role": normalized_role,
                        "content": content.strip()[:500]
                    })

    persona_slots = {}
    if isinstance(active_persona, dict):
        for k in ["gender", "caste", "state", "occupation", "is_disabled", "is_student"]:
            v = active_persona.get(k)
            if v and str(v).lower() not in ("all", "any", "other", "none"):
                persona_slots[k] = v
        if active_persona.get("label"):
            persona_slots["target_subject"] = active_persona["label"]

    accumulated_slots = dict(persona_slots)
    accumulated_keywords = []

    for turn in sanitized_history:
        if turn["role"] == "user":
            prev_s, _, prev_k = extract_entities_and_slots(turn["content"])
            accumulated_slots.update(prev_s)
            accumulated_keywords.extend(prev_k)

    extracted_slots, domains, keywords = extract_entities_and_slots(raw_message)
    accumulated_slots.update(extracted_slots)
    slots = accumulated_slots

    all_keywords = list(set(accumulated_keywords + keywords))
    retrieved_schemes = retrieve_grounded_schemes(all_keywords or keywords, slots, raw_message=raw_message, limit=3)

    client_ip = "127.0.0.1"
    try:
        client_ip = get_client_ip()
    except Exception:
        pass

    allowed, retry_after, _ = acquire_rate_limit_slot(
        endpoint_group="gemini_ai",
        client_ip=client_ip,
        global_limit=13,
        client_limit=5,
        window_sec=60
    )

    effective_lang = "hi" if (lang == "hi" or any("\u0900" <= ch <= "\u097F" for ch in raw_message)) else "en"
    llm_reply = None
    rate_limited = False
    if allowed:
        llm_reply = call_gemini_rag(raw_message, retrieved_schemes, slots, history=sanitized_history, lang=effective_lang)
    else:
        rate_limited = True

    if not llm_reply:
        reply = fallback_deterministic_reply(raw_message, retrieved_schemes, domains, slots, lang=effective_lang)
        if rate_limited:
            reply = f"*(High AI traffic — serving verified rulebook response)*\n\n" + reply
    else:
        reply = llm_reply

    compact_cards = []
    for s in retrieved_schemes[:3]:
        compact_cards.append({
            "id": str(s.get("_id") or s.get("id")),
            "title": s.get("title"),
            "category": s.get("category", "general"),
            "benefits": s.get("benefits", "Government Assistance"),
            "ministry": s.get("ministry", "Government of India"),
            "application_url": s.get("application_url", "#")
        })

    suggested_followups = []
    if domains:
        d = list(domains)[0]
        if d == "farmer":
            suggested_followups = ["How to register for PM-KISAN?", "Crop damage insurance process", "Documents required for KCC"]
        elif d in ("scholarship", "student"):
            suggested_followups = ["NSP scholarship deadline", "Post-matric eligibility criteria", "Free coaching schemes"]
        elif d == "health":
            suggested_followups = ["Check Ayushman eligibility", "Empaneled hospitals list", "Maternity benefit amount"]
        elif d == "loan":
            suggested_followups = ["Mudra loan interest rate", "Collateral-free business credit", "Street vendor PM SVANidhi"]

    return {
        "reply": reply,
        "matched_schemes": compact_cards,
        "extracted_slots": slots,
        "domains": list(domains) if domains else [],
        "suggested_followups": suggested_followups,
        "engine": "gemini-3.5-flash-lite" if llm_reply else "rulebook_engine",
        "rate_limited": rate_limited
    }

@chatbot_bp.route('/api/chatbot', methods=['POST'])
def chatbot_reply():
    """
    RAG-grounded citizen chatbot endpoint with multilingual code-mixed NLU,
    SQLite FTS5 knowledge retrieval, and transparent eligibility explainability.
    Enforces server-wide 13 RPM rate-limit to protect Gemini free-tier quota,
    gracefully falling back to verified rulebook matching when quota is busy.
    """
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or 'message' not in data:
            return jsonify({"error": "No message provided"}), 400

        raw_message = data.get('message')
        if not isinstance(raw_message, str) or not raw_message.strip():
            return jsonify({"error": "Message must be a non-empty string"}), 400

        if len(raw_message) > 500:
            return jsonify({"error": "Message too long (max 500 characters)"}), 400

        # Validate history payload (multi-turn memory window)
        raw_history = data.get("history") or []
        sanitized_history = []
        if isinstance(raw_history, list):
            for item in raw_history[-6:]:
                if isinstance(item, dict):
                    role = item.get("role")
                    content = item.get("content")
                    if role in ("user", "model", "assistant") and isinstance(content, str):
                        normalized_role = "user" if role == "user" else "model"
                        sanitized_history.append({
                            "role": normalized_role,
                            "content": content.strip()[:500]
                        })

        ui_lang = data.get("ui_lang") or data.get("lang")
        if ui_lang not in ("en", "hi"):
            ui_lang = None

        ALLOWED_PREF_LANGS = {
            "auto", "English", "Hindi", "Hinglish", "Tamil", "Telugu",
            "Bengali", "Marathi", "Gujarati", "Kannada", "Malayalam", "Punjabi", "Odia"
        }
        raw_pref_lang = str(data.get("preferred_lang") or "").strip()
        preferred_lang = raw_pref_lang if raw_pref_lang in ALLOWED_PREF_LANGS else None

        # Extract slots from current message first
        extracted_slots, domains, keywords = extract_entities_and_slots(raw_message)

        # Fast-path pure greetings / help / thanks so 'namaste' NEVER matches the NAMASTE sanitation scheme!
        clean_msg = re.sub(r'[^\w\s]', '', raw_message.lower()).strip()
        if clean_msg in ("namaste", "namaskar", "pranam", "hi", "hello", "hey", "help", "madad", "options", "bye", "alvida", "dhanyawad", "thanks", "thank you"):
            greet_reply = fallback_deterministic_reply(raw_message, [], [], {})
            return jsonify({
                "status": "ok",
                "reply": greet_reply,
                "bot": "Saral Niti Sahayak",
                "matched_schemes": [],
                "extracted_slots": {},
                "target_subject": None,
                "inferred_relationship": None,
                "suggested_followups": [
                    "PM-KISAN eligibility for farmers",
                    "Ayushman Bharat free health card",
                    "Widow or Old Age Pension eligibility"
                ],
                "engine": "greeting_fast_path",
                "rate_limited": False
            }), 200

        # Guard: Do NOT answer gibberish/nonsense or off-topic queries with stale context or random schemes!
        if is_gibberish_or_unrecognized(raw_message, extracted_slots, domains, keywords):
            lang = detect_query_language(raw_message, ui_lang=ui_lang)
            if lang == "Hindi":
                clarify = (
                    "माफ़ कीजिए, मैं आपका सवाल ठीक से समझ नहीं पाया। 🙏\n\n"
                    "आप मुझसे सरकारी योजनाओं, पात्रता, या ज़रूरी कागज़ों के बारे में पूछ सकते हैं - जैसे:\n"
                    "• PM-KISAN किसान सम्मान निधि की पात्रता\n"
                    "• आयुष्मान भारत ₹5 लाख हेल्थ कार्ड\n"
                    "• विधवा या वृद्धावस्था पेंशन\n"
                    "• PM आवास योजना (शहरी / ग्रामीण)"
                )
            else:
                clarify = (
                    "I didn't quite catch that! 🙏 Please ask a question about a government scheme, eligibility, or documents.\n\n"
                    "You can try asking:\n"
                    "• PM-KISAN eligibility for farmers\n"
                    "• Ayushman Bharat ₹5 lakh health card\n"
                    "• Widow or Old Age Pension eligibility\n"
                    "• PM Awas Yojana Urban income limit"
                )
            return jsonify({
                "status": "ok",
                "reply": clarify,
                "bot": "Saral Niti Sahayak",
                "matched_schemes": [],
                "extracted_slots": {},
                "target_subject": None,
                "inferred_relationship": None,
                "suggested_followups": [
                    "PM-KISAN eligibility for farmers",
                    "Ayushman Bharat free health card",
                    "PM Awas Yojana Urban income limit"
                ],
                "engine": "clarification_guard",
                "rate_limited": False
            }), 200

        # Slot Accumulation Waterfall (prevent cross-turn topic poisoning!):
        # Only inherit soft demographic slots (state/caste/income) when the user starts a NEW topic.
        # Only inherit relationship/target_subject/keywords when current message is a direct follow-up.
        persona_slots = {}
        active_persona = data.get("active_persona") or data.get("persona")
        lang = data.get("lang", "auto")
        if isinstance(active_persona, dict):
            for k in ["age", "gender", "caste", "state", "occupation", "relationship"]:
                v = active_persona.get(k)
                if v and str(v).lower() not in ("all", "any", "other", "none"):
                    persona_slots[k] = v
            if active_persona.get("label"):
                persona_slots["target_subject"] = active_persona["label"]

        msg_l = raw_message.lower()
        names_explicit_scheme = any(s in msg_l for s in (
            "pm-kisan", "pm kisan", "pmkisan", "ayushman", "pmjay", "pm-jay",
            "pmay", "pm awas", "awas yojana", "mudra", "svanidhi", "fasal bima",
            "pmfby", "kcc", "sukanya", "atal pension", "ujjwala", "swachh bharat",
            "nsp", "stand up india"
        ))

        accumulated_slots = dict(persona_slots)
        accumulated_keywords = []

        # If current message names a specific scheme, treat it as a fresh topic (don't poison with prior relationship/keywords)
        if names_explicit_scheme:
            for k in ("relationship", "target_subject", "is_widow", "is_differently_abled", "is_pregnant"):
                accumulated_slots.pop(k, None)
        else:
            for turn in sanitized_history:
                if turn["role"] == "user":
                    prev_s, _, prev_k = extract_entities_and_slots(turn["content"])
                    # Always carry soft demographic context (state, caste, age, gender, occupation)
                    for sk in ("state", "caste", "age", "gender", "occupation"):
                        if sk in prev_s:
                            accumulated_slots[sk] = prev_s[sk]
                    # Only carry subject/occupation/keywords if current turn has no fresh domain keywords of its own
                    if not domains and not keywords:
                        accumulated_slots.update(prev_s)
                        accumulated_keywords.extend(prev_k)

        accumulated_slots.update(extracted_slots)
        slots = accumulated_slots

        # Merge keywords (current turn keywords take strict priority)
        all_keywords = list(set(keywords)) if keywords else list(set(accumulated_keywords))

        # Step 2: SQLite FTS5 RAG Knowledge Base Retrieval (BM25 ranked + flagship alias aware)
        retrieved_schemes = retrieve_grounded_schemes(all_keywords, slots, raw_message=raw_message, limit=3)

        # Step 2b: Check bounded TTL cache for standalone (non-follow-up) queries
        resolved_lang = detect_query_language(raw_message, ui_lang=ui_lang, preferred_lang=preferred_lang)
        use_cache = (not sanitized_history or names_explicit_scheme)
        cache_key = _chat_cache_key(raw_message, resolved_lang, slots) if use_cache else None
        cached_llm_reply = _get_cached_chat_reply(cache_key) if cache_key else None

        effective_lang = "hi" if (lang == "hi" or any("\u0900" <= ch <= "\u097F" for ch in raw_message)) else "en"
        llm_reply = None
        rate_limited = False
<<<<<<< HEAD
        if allowed:
            # LLM Synthesis with Gemini 3.5 Flash Lite + Multi-Turn Memory
            llm_reply = call_gemini_rag(raw_message, retrieved_schemes, slots, history=sanitized_history, lang=effective_lang)
=======
        cache_hit = False

        if cached_llm_reply:
            llm_reply = cached_llm_reply
            cache_hit = True
>>>>>>> 31682242a0ecad5344cfb93d811f6ffa1f2384d7
        else:
            # Step 3: Shared Rate Limit Check (13 RPM Global Ceiling / 5 RPM per IP)
            client_ip = get_client_ip()
            allowed, retry_after, _ = acquire_rate_limit_slot(
                endpoint_group="gemini_ai",
                client_ip=client_ip,
                global_limit=13,
                client_limit=5,
                window_sec=60,
                daily_limit=500
            )
            if allowed:
                # Do not pass polluted old history if the user just switched to a brand-new scheme
                history_for_llm = [] if names_explicit_scheme else sanitized_history
                llm_reply = call_gemini_rag(
                    raw_message, retrieved_schemes, slots,
                    history=history_for_llm, ui_lang=ui_lang, preferred_lang=preferred_lang
                )
                if llm_reply and cache_key:
                    _set_cached_chat_reply(cache_key, llm_reply)
            else:
                rate_limited = True

        # Step 4: Robust deterministic fallback if Gemini is offline, unconfigured, or rate-limited
        if not llm_reply:
            reply = fallback_deterministic_reply(raw_message, retrieved_schemes, domains, slots, lang=effective_lang)
            if rate_limited:
                reply = "Note: High AI traffic - showing verified rulebook response.\n\n" + reply
        else:
            reply = llm_reply

        # Prepare compact structured cards for frontend rendering
        compact_cards = []
        for s in retrieved_schemes[:3]:
            compact_cards.append({
                "id": str(s.get("_id") or s.get("id")),
                "title": s.get("title"),
                "category": s.get("category", "general"),
                "benefits": s.get("benefits", "Government Assistance"),
                "ministry": s.get("ministry", "Government of India"),
                "application_url": s.get("application_url", "#")
            })

        # Contextual follow-up suggestions
        suggested_followups = []
        if domains:
            d = list(domains)[0]
            if d == "farmer":
                suggested_followups = ["How to register for PM-KISAN?", "Crop damage insurance process", "Documents required for KCC"]
            elif d in ("scholarship", "student"):
                suggested_followups = ["NSP scholarship deadline", "Post-matric eligibility criteria", "Free coaching schemes"]
            elif d == "health":
                suggested_followups = ["Check Ayushman eligibility", "Empaneled hospitals list", "Maternity benefit amount"]
            elif d == "loan":
                suggested_followups = ["Mudra loan interest rate", "Collateral-free business credit", "Street vendor PM SVANidhi"]

        return jsonify({
            "status": "ok",
            "reply": reply,
            "bot": "Saral Niti Sahayak",
            "matched_schemes": compact_cards,
            "extracted_slots": slots,
            "target_subject": slots.get("target_subject"),
            "inferred_relationship": slots.get("relationship"),
            "suggested_followups": suggested_followups,
            "engine": "gemini-cache" if cache_hit else ("gemini-3.5-flash-lite" if llm_reply else "rulebook_engine"),
            "cache_hit": cache_hit,
            "rate_limited": rate_limited
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
