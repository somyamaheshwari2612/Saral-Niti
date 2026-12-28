# backend/routes/chatbot.py
# Lean Production-Grade RAG Chatbot Engine with Code-Mixed & Vernacular NLU
# Grounded with SQLite FTS5 Scheme Knowledge Base & Powered by Gemini 3.5 Flash Lite

import os
import re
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


def retrieve_grounded_schemes(keywords, slots, raw_message="", limit=4):
    """
    Queries local SQLite FTS5 database to retrieve top matching scheme rulebooks.
    Uses extracted keywords + state, with intelligent fallback to raw search terms
    or flagship initiatives.
    """
    try:
        con = get_db_connection()
        cur = con.cursor()

        # 1. Primary search: extracted keywords + state
        terms = []
        if keywords:
            clean_kws = []
            for k in keywords:
                clean_k = re.sub(r"[^\w\s]", "", k).strip()
                if clean_k:
                    clean_kws.append(f'"{clean_k}"')
            if clean_kws:
                terms.append(f"({' OR '.join(clean_kws)})")

        if slots.get("state"):
            terms.append(f'"{slots["state"]}"')

        if terms:
            fts_query = " AND ".join(terms)
            cur.execute("""
                SELECT s.* FROM schemes s
                JOIN schemes_fts f ON s.id = f.rowid
                WHERE s.is_active = 1 AND schemes_fts MATCH ?
                LIMIT ?
            """, (fts_query, limit))
            rows = cur.fetchall()
            if rows:
                return [row_to_dict(r) for r in rows]

        # 2. Secondary search: search raw meaningful words from user message
        if raw_message:
            words = [w.strip() for w in re.findall(r'[a-zA-Z]{3,}', raw_message.lower())]
            stop_words = {"the", "and", "for", "are", "with", "from", "how", "what", "where", "which", "want", "need", "can", "tell"}
            filtered_words = [f'"{w}"' for w in words if w not in stop_words][:4]
            if filtered_words:
                try:
                    fts_query2 = " OR ".join(filtered_words)
                    cur.execute("""
                        SELECT s.* FROM schemes s
                        JOIN schemes_fts f ON s.id = f.rowid
                        WHERE s.is_active = 1 AND schemes_fts MATCH ?
                        LIMIT ?
                    """, (fts_query2, limit))
                    rows = cur.fetchall()
                    if rows:
                        return [row_to_dict(r) for r in rows]
                except Exception:
                    pass

        # 3. Flagship central welfare schemes fallback (instead of arbitrary ID order)
        cur.execute("""
            SELECT s.* FROM schemes s
            WHERE s.is_active = 1 AND (
                s.title LIKE '%PM-KISAN%' OR s.title LIKE '%Ayushman%' OR 
                s.title LIKE '%Awas%' OR s.title LIKE '%Mudra%' OR s.title LIKE '%Scholarship%'
            )
            ORDER BY s.id ASC
            LIMIT ?
        """, (limit,))
        rows = cur.fetchall()
        return [row_to_dict(r) for r in rows]
    except Exception:
        return []
    except Exception:
        return []


def call_gemini_rag(user_message, schemes, slots, history=None, lang="auto"):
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

    lang_note = ""
    if lang == "hi" or any('\u0900' <= ch <= '\u097F' for ch in user_message):
        lang_note = "\n9. IMPORTANT: Respond in clear, warm, simple Devanagari Hindi (सरल हिंदी) with bullet points."

    system_instructions = (
        "You are 'Saral Niti Sahayak' (सरल नीति सहायक), an empathetic, transparent government welfare scheme assistant for Indian citizens.\n"
        "Guidelines:\n"
        "1. Respond naturally in the SAME language or code-mixed style (Hindi, Hinglish, or English) the citizen used.\n"
        "2. Base your response strictly on the provided OFFICIAL SCHEME CONTEXT below. Never hallucinate eligibility or promise guaranteed approvals.\n"
        "3. Translate bureaucratic jargon into warm, conversational, easy-to-understand explanations.\n"
        "4. If a scheme does not fit their situation, kindly explain why and point them to an eligible alternative.\n"
        "5. Always cite the official application portal URL.\n"
        "6. Keep responses concise, structured with bullet points, and under 150 words.\n"
        "7. If the citizen asks about DBT payment failures, rejection, or bank issues, explain Aadhaar-NPCI mapper seeding (*99*99*1#) and name matching between Aadhaar and bank passbook."
        f"{subject_note}{lang_note}\n\n"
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
            "maxOutputTokens": 350
        }
    }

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

        # Fallback to combined prompt if model rejects systemInstruction
        combined_prompt = f"{system_instructions}\n\nCITIZEN MESSAGE: {user_message}\n\nASSISTANT RESPONSE:"
        res_fb = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": combined_prompt}]}],
                "generationConfig": {"temperature": 0.25, "maxOutputTokens": 350}
            },
            timeout=8
        )
        if res_fb.status_code == 200:
            res_json = res_fb.json()
            return res_json.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
    except Exception:
        pass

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

    if "farmer" in msg or "kisan" in msg:
        return (
            "Here are verified government schemes for farmers:\n"
            "1. PM-KISAN — ₹6,000/year income support directly via DBT\n"
            "2. Pradhan Mantri Fasal Bima Yojana (PMFBY) — Comprehensive crop damage insurance\n"
            "3. Kisan Credit Card (KCC) — Low-interest institutional agriculture credit"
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
            "1. Ayushman Bharat (PM-JAY) — Free hospitalization coverage up to ₹5 lakh\n"
            "2. Janani Suraksha Yojana — Safe motherhood and institutional delivery incentive\n"
            "3. Pradhan Mantri Bhartiya Janaushadhi Pariyojana — Affordable generic medicines"
        )

    # D. Scholarships & Students
    if "scholarship" in msg or "scholar" in msg or "chhatravritti" in msg:
        return (
            "Here are verified scholarship schemes available:\n"
            "1. National Scholarship Portal (NSP) — Central and UGC schemes\n"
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

    # F. Housing & Shelter (PMAY)
    if any(k in msg for k in ["housing", "makan", "ghar", "awas", "pm awas", "kutcha"]):
        return (
            "**Pradhan Mantri Awas Yojana (PMAY)** provides financial assistance for pucca house construction:\n\n"
            "• **PMAY-Gramin (Rural):** Direct financial assistance of ₹1,20,000 in plains and ₹1,30,000 in hilly/difficult regions, plus 90 days of MGNREGS wage labor support.\n"
            "• **PMAY-Urban:** Credit-Linked Subsidy Scheme (CLSS) offering upfront interest subsidies up to ₹2.67 lakh for Economically Weaker Sections (EWS) and LIG.\n"
            "• **Eligibility:** Household must not own a pucca house anywhere in India and must be listed in SECC deprivation data.\n"
            "• **Official Portal:** https://pmayg.nic.in"
        )

    # G. Women & Child Welfare
    if "women" in msg or "mahila" in msg or "maternity" in msg:
        return (
            "Here are major welfare initiatives dedicated for women:\n"
            "1. Pradhan Mantri Matru Vandana Yojana — Maternity cash benefits\n"
            "2. Ujjwala Yojana — Free LPG connections for rural households\n"
            "3. Beti Bachao Beti Padhao — Girl child education & protection"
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

        # Slot Accumulation Waterfall:
        # Priority 1: Start with active persona (if supplied from SaralFamilyVault)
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

        accumulated_slots = dict(persona_slots)
        accumulated_keywords = []

        # Priority 2: Accumulate demographic slots from prior user messages in history
        for turn in sanitized_history:
            if turn["role"] == "user":
                prev_s, _, prev_k = extract_entities_and_slots(turn["content"])
                accumulated_slots.update(prev_s)
                accumulated_keywords.extend(prev_k)

        # Priority 3: Extract slots from current message (overrides earlier slots)
        extracted_slots, domains, keywords = extract_entities_and_slots(raw_message)
        accumulated_slots.update(extracted_slots)
        slots = accumulated_slots

        # Merge keywords across history and current turn
        all_keywords = list(set(accumulated_keywords + keywords))

        # Step 2: SQLite FTS5 RAG Knowledge Base Retrieval
        retrieved_schemes = retrieve_grounded_schemes(all_keywords or keywords, slots, raw_message=raw_message, limit=3)

        # Step 3: Shared Rate Limit Check (13 RPM Global Ceiling / 5 RPM per IP)
        client_ip = get_client_ip()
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
            # LLM Synthesis with Gemini 3.5 Flash Lite + Multi-Turn Memory
            llm_reply = call_gemini_rag(raw_message, retrieved_schemes, slots, history=sanitized_history, lang=effective_lang)
        else:
            rate_limited = True

        # Step 4: Robust deterministic fallback if Gemini is offline, unconfigured, or rate-limited
        if not llm_reply:
            reply = fallback_deterministic_reply(raw_message, retrieved_schemes, domains, slots, lang=effective_lang)
            if rate_limited:
                reply = f"*(High AI traffic — serving verified rulebook response)*\n\n" + reply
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
            "engine": "gemini-3.5-flash-lite" if llm_reply else "rulebook_engine",
            "rate_limited": rate_limited
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
