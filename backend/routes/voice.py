# backend/routes/voice.py
# Voice-First Vernacular Input & Anti-Hallucination Query Normalizer for Rural Bharat
# Cascading Speech-to-Text: Tier 1 (whisper-large-v3-turbo) -> Tier 2 (whisper-large-v3) -> Tier 3 (Client Native STT)
# Guarded by 18 RPM ceiling to eliminate concurrency crashes and Groq 429 rate limit errors.
# Pan-Indian Multilingual & Code-Mixed: Hindi, Hinglish, Tamil (Tanglish), Telugu (Tenglish), Bengali (Banglish), Marathi (Marathish), Kannada.

import os
import re
import json
import requests
from flask import Blueprint, request, jsonify
from database import get_schemes_collection, scheme_to_dict, acquire_rate_limit_slot

voice_bp = Blueprint("voice", __name__)

# Concurrency & Rate Limiting Constants
GROQ_RPM_CEILING = 9      # Individual 9 RPM ceiling per Groq Whisper model (buffer below 10 RPM)
GROQ_RPD_CEILING = 100    # Individual 100 RPD daily ceiling per Groq Whisper model
CLIENT_RPM_CEILING = 5    # Fair-use per client IP to prevent single-user starvation
WINDOW_SECONDS = 60       # 60-second sliding rate limiting window

ALLOWED_AUDIO_MIMES = {
    'audio/webm', 'audio/wav', 'audio/ogg', 'audio/mp4', 'audio/mpeg', 
    'audio/x-m4a', 'audio/mp3', 'audio/aac', 'video/webm', 'application/octet-stream'
}

# ══════════════════════════════════════════════════
#  STOPWORD & CONNECTOR DICTIONARIES (PAN-INDIAN VERNACULAR + EN)
# ══════════════════════════════════════════════════
HINDI_CONNECTORS = {
    # Romanized Hinglish
    'kya', 'hai', 'hain', 'tha', 'the', 'thi', 'ke', 'ki', 'ka', 'ko', 'se', 'me', 'mein', 
    'par', 'pe', 'liye', 'aur', 'ya', 'koi', 'kuch', 'bhi', 'to', 'toh', 'hi', 'ab', 'tak',
    'mujhe', 'mera', 'meri', 'mere', 'hum', 'humko', 'hume', 'hamara', 'hamare', 'hamaare', 
    'unka', 'unki', 'unke', 'unhe', 'unko', 'aap', 'aapka', 'aapki', 'aapke', 'tum', 'tumhara',
    'batao', 'chahiye', 'bataiye', 'hoga', 'hogi', 'hoge', 'kaise', 'milega', 'milegi', 'milege',
    'milta', 'milte', 'milti', 'milna', 'dena', 'karo', 'karna', 'kare', 'karen', 'hota', 'hote', 'hoti',
    'raha', 'rahe', 'rahi', 'hua', 'hue', 'hui', 'sakta', 'sakte', 'sakti', 'bata', 'de', 'do', 'jaise', 'aise',
    'bhai', 'sahab', 'sahib', 'sir', 'madam', 'kripya', 'please', 'namaste', 'shukriya', 'thanks',
    'sarkari', 'sarkar', 'yojana', 'yojna', 'yojanaye', 'scheme', 'schemes', 'portal', 'kitna', 'kitni',
    'paise', 'paisa', 'rupaye', 'rupiye', 'baare', 'wala', 'wali', 'wale', 'bhi',
    # Native Devanagari Script (देवनागरी)
    'क्या', 'है', 'हैं', 'था', 'थे', 'थी', 'के', 'की', 'का', 'को', 'से', 'में', 'मे', 'पर', 'पे',
    'लिए', 'और', 'या', 'कोई', 'कुछ', 'भी', 'तो', 'ही', 'अब', 'तक', 'मुझे', 'मेरा', 'मेरी', 'मेरे',
    'हम', 'हमको', 'हमें', 'हमारा', 'हमारे', 'उनका', 'उनकी', 'उनके', 'उन्हें', 'उनको', 'आप', 'आपका',
    'आपकी', 'आपके', 'तुम', 'तुम्हारा', 'बताओ', 'चाहिए', 'बताइए', 'होगा', 'होगी', 'होंगे', 'कैसे',
    'मिलेगा', 'मिलेगी', 'मिलेंगे', 'मिलता', 'मिलते', 'मिलती', 'मिलना', 'देना', 'करो', 'करना', 'करें',
    'होता', 'होते', 'होती', 'रहा', 'रहे', 'रही', 'हुआ', 'हुए', 'हुई', 'सकता', 'सकते', 'सकती', 'बता',
    'दे', 'दो', 'जैसे', 'ऐसे', 'भाई', 'साहब', 'सर', 'मैडम', 'कृपया', 'प्लीज', 'नमस्ते', 'शुक्रिया',
    'धन्यवाद', 'सरकारी', 'सरकार', 'योजना', 'योजनाएं', 'योजनाओं', 'पोर्टल', 'कितना', 'कितनी', 'पैसे',
    'पैसा', 'रुपये', 'रुपए', 'रुपया', 'बारे', 'वाला', 'वाली', 'वाले'
}

REGIONAL_CONNECTORS = {
    # ── Tamil & Tanglish ──
    'en', 'ennoda', 'enga', 'edhavadhu', 'edhachum', 'irukka', 'irukku', 
    'venum', 'vendum', 'sollinga', 'sollunga', 'kedaikkuma', 'pathi', 'pathina', 
    'la', 'ku', 'oda', 'kaaga', 'ippo', 'eppadi', 'kooda', 'illai', 'dhan', 'mattum',
    'இருக்கு', 'வேணும்', 'சொல்லுங்க', 'கிடைக்குமா', 'எதாவது',

    # ── Telugu & Tenglish ──
    'maa', 'naa', 'aayanaki', 'aameki', 'unda', 'undi', 'unnaya', 'kaavali', 
    'cheppandi', 'cheppu', 'dorukuthunda', 'gurinchi', 'lo', 'ki', 'kosam', 'ela', 
    'eppudu', 'kooda', 'kadha', 'enti', 'emanna', 'unnam',
    'ఉందా', 'కావాలి', 'చెప్పండి', 'గురించి', 'కోసం',

    # ── Bengali & Banglish ──
    'amar', 'amader', 'jonno', 'kono', 'kichu', 'achhe', 'hobe', 'dorkar', 'bolun', 
    'pawa', 'jabe', 'kivabe', 'ki', 'bhalo', 'ektu', 'amake',
    'আছে', 'হবে', 'দরকার', 'বলুন', 'জন্য', 'কোনো', 'পাওয়া',

    # ── Marathi & Marathish ──
    'majhya', 'amchya', 'tyanchya', 'sathi', 'kahi', 'aahe', 'aahet', 'pahije', 
    'sanga', 'milen', 'milnar', 'kasa', 'kase', 'chya', 'madhe', 'war', 'tari',
    'माझ्या', 'आमच्या', 'साठी', 'काही', 'आहे', 'पाहिजे', 'सांगा', 'मिळेल',

    # ── Kannada & Kanglish ──
    'nanna', 'namdu', 'beku', 'ideya', 'ide', 'helu', 'helangi', 'sigutha', 
    'bagge', 'alli', 'keli', 'enu', 'yaava',
    'ಇದೆ', 'ಬೇಕು', 'ಹೇಳಿ'
}

ENGLISH_CONNECTORS = {
    'is', 'are', 'am', 'was', 'were', 'be', 'been', 'being',
    'the', 'a', 'an', 'and', 'or', 'for', 'to', 'in', 'on', 'at', 'of', 'by', 'with', 'about',
    'tell', 'me', 'how', 'what', 'where', 'which', 'who', 'whom', 'whose', 'why',
    'can', 'could', 'would', 'should', 'shall', 'will', 'may', 'might',
    'i', 'we', 'he', 'she', 'it', 'they', 'them', 'my', 'our', 'their', 'his', 'her', 'its', 'us', 'you', 'your',
    'get', 'any', 'some', 'there', 'here', 'do', 'does', 'did', 'have', 'has', 'had', 'from',
    'give', 'help', 'details', 'information', 'apply', 'applying', 'eligible', 'want', 'need',
    'government', 'govt', 'scheme', 'schemes', 'yojana', 'portal', 'please', 'sir', 'madam'
}

ALL_CONNECTORS = HINDI_CONNECTORS | REGIONAL_CONNECTORS | ENGLISH_CONNECTORS

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
    "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
    "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
    "Uttarakhand", "West Bengal", "Delhi", "Jammu and Kashmir", "Ladakh"
]

DEVANAGARI_STATES = {
    "उत्तर प्रदेश": "Uttar Pradesh", "बिहार": "Bihar", "राजस्थान": "Rajasthan",
    "मध्य प्रदेश": "Madhya Pradesh", "महाराष्ट्र": "Maharashtra", "पश्चिम बंगाल": "West Bengal",
    "गुजरात": "Gujarat", "हरियाणा": "Haryana", "पंजाब": "Punjab", "दिल्ली": "Delhi",
    "झारखंड": "Jharkhand", "छत्तीसगढ़": "Chhattisgarh", "उत्तराखंड": "Uttarakhand",
    "तमिलनाडु": "Tamil Nadu", "कर्नाटक": "Karnataka", "ओडिशा": "Odisha", "असम": "Assam",
    "తెలంగాణ": "Telangana", "ఆంధ్ర ప్రదేశ్": "Andhra Pradesh", "தமிழ்நாடு": "Tamil Nadu", "পশ্চিমবঙ্গ": "West Bengal"
}


def _matches_any_root(tokens, roots):
    """Matches words by equality or root prefix (to handle case endings like ponnu -> ponnukku, raithu -> raithuki)."""
    for t in tokens:
        for r in roots:
            if t == r or t.startswith(r) or (len(r) > 3 and r in t):
                return True
    return False


def extract_dynamic_search_schema(raw_text):
    """
    Strips conversational noise, punctuation (including Devanagari purna viram), and filler particles.
    Extracts high-intent domain entities (beneficiary, category, state, keywords).
    Pan-Indian Multilingual & Code-Mixed Support:
    - Hindi / Hinglish
    - Tamil / Tanglish
    - Telugu / Tenglish
    - Bengali / Banglish
    - Marathi / Marathish
    - English
    """
    if not raw_text or not isinstance(raw_text, str):
        return {
            "intent": "general_inquiry",
            "beneficiary": None,
            "category": None,
            "state": None,
            "genuine_keywords": [],
            "clean_search_query": ""
        }

    # Clean punctuation, including Devanagari purna viram (। / ॥), dashes, and quotes
    cleaned = re.sub(r'[\?!,.:;\-_/\\()\[\]"\'\n\r\u0964\u0965\u2014\u2013\u201c\u201d\u2018\u2019]', ' ', raw_text.lower()).strip()
    tokens = [t for t in re.split(r'\s+', cleaned) if t]

    # 1. State extraction (English & Regional scripts)
    detected_state = None
    lower_raw = raw_text.lower()
    for state_name in INDIAN_STATES:
        if state_name.lower() in lower_raw:
            detected_state = state_name
            break
    if not detected_state:
        for reg_name, eng_name in DEVANAGARI_STATES.items():
            if reg_name.lower() in lower_raw or reg_name in raw_text:
                detected_state = eng_name
                break
    if not detected_state:
        if re.search(r'\b(up|uttar pradesh|u\.p\.)\b', lower_raw):
            detected_state = "Uttar Pradesh"
        elif re.search(r'\b(mp|madhya pradesh|m\.p\.)\b', lower_raw):
            detected_state = "Madhya Pradesh"
        elif re.search(r'\b(wb|west bengal|bangla|bengal)\b', lower_raw):
            detected_state = "West Bengal"
        elif re.search(r'\b(tn|tamil nadu|tamilnadu)\b', lower_raw):
            detected_state = "Tamil Nadu"
        elif re.search(r'\b(ap|andhra|andhra pradesh)\b', lower_raw):
            detected_state = "Andhra Pradesh"
        elif re.search(r'\b(ts|telangana)\b', lower_raw):
            detected_state = "Telangana"
        elif re.search(r'\b(mh|maharashtra)\b', lower_raw):
            detected_state = "Maharashtra"

    # 2. Beneficiary / Persona extraction (Pan-Indian Code-Mixed & Vernacular Root Matching)
    girl_roots = [
        'beti', 'kanya', 'ladki', 'girl', 'daughter', 'shadi', 'बेटी', 'कन्या', 'लड़की', 'पुत्री',
        'ponnu', 'magal', 'penkuzhandhai', 'பெண்', 'மகள்',
        'kuthuru', 'koothuru', 'ammayi', 'chinnaari', 'కూతురు', 'అమ్మాయి',
        'meye', 'kanya', 'মেয়ে', 'কন্যা',
        'mulgi', 'muli', 'lek', 'मुलगी', 'मुली'
    ]
    student_roots = [
        'student', 'chhatra', 'vidyarthi', 'padhai', 'study', 'college', 'school', 'coaching', 'छात्र', 'छात्रा', 'विद्यार्थी', 'पढ़ाई', 'शिक्षा',
        'maanavar', 'manavar', 'padippu', 'kalvi', 'மாணவர்', 'மாணவி', 'படிப்பு',
        'vidyarthi', 'chaduvu', 'విద్యార్థి', 'చదువు',
        'chhatra', 'chhatri', 'porasuna', 'shikkha', 'ছাত্র', 'ছাত্রী',
        'vidyarthi', 'shikshan', 'विद्यार्थी', 'शिक्षण'
    ]
    farmer_roots = [
        'kisan', 'farmer', 'krishi', 'kheti', 'kashtkar', 'batai', 'किसान', 'कृषि', 'खेती', 'काश्तकार',
        'vivasayi', 'uzhavar', 'vivasaayi', 'விவசாயி', 'உழவர்',
        'raithu', 'rythu', 'karshakudu', 'రైతు',
        'chashi', 'krishak', 'চাষী', 'কৃষক',
        'shetkari', 'baliraja', 'शेतकरी',
        'raitha', 'raitharu', 'ರೈತ'
    ]
    woman_roots = [
        'mahila', 'women', 'woman', 'aurat', 'mataji', 'mother', 'nari', 'patni', 'महिला', 'महिलाएं', 'औरत', 'माताजी', 'माता', 'नारी', 'पत्नी',
        'magalir', 'penngal', 'thaai', 'amma', 'மகளிர்', 'பெண்கள்', 'தாய்', 'அம்மா',
        'mahilalu', 'streelu', 'aadavallu', 'amma', 'మహిళలు', 'స్త్రీలు', 'అమ్మ',
        'mohila', 'nari', 'ma', 'মহিলা', 'নারী', 'মা',
        'mahila', 'stri', 'aai', 'महिला', 'स्त्री', 'आई'
    ]
    senior_roots = [
        'bujurg', 'senior', 'vriddha', 'elderly', 'dada', 'dadi', 'grandfather', 'grandmother', 'old', 'बुजुर्ग', 'वृद्ध', 'वृद्धा', 'वरिष्ठ', 'दादा', 'दादी',
        'thaatha', 'paatti', 'vayadhanavargal', 'muthiyor', 'தாத்தா', 'பாட்டி', 'முதியோர்',
        'thatha', 'avva', 'peddalu', 'musalivallu', 'తాత', 'అవ్వ', 'వృద్ధులు',
        'thakurda', 'thakuma', 'briddho', 'বয়স্ক', 'বৃদ্ধ',
        'aajoba', 'aaji', 'vriddha', 'म्हातारे', 'आजोबा', 'आजी'
    ]
    disabled_roots = [
        'divyang', 'viklang', 'disabled', 'handicap', 'disability', 'दिव्यांग', 'विकलांग', 'अपंग',
        'matruthiranaligal', 'oonamutra', 'மாற்றுத்திறனாளிகள்',
        'vikalamgulu', 'divyamgulu', 'వికలాంగులు',
        'protibondhi', 'প্রতিবন্ধী',
        'divyang', 'apaksh', 'दिव्यांग'
    ]
    widow_roots = [
        'vidhwa', 'widow', 'विधवा', 'kaimpen', 'vidhava', 'বিধবা', 'கைம்பெண்'
    ]

    has_girl = _matches_any_root(tokens, girl_roots)
    has_student = _matches_any_root(tokens, student_roots)
    has_farmer = _matches_any_root(tokens, farmer_roots)
    has_woman = _matches_any_root(tokens, woman_roots)
    has_senior = _matches_any_root(tokens, senior_roots)
    has_disabled = _matches_any_root(tokens, disabled_roots)
    has_widow = _matches_any_root(tokens, widow_roots)

    detected_beneficiary = None
    if has_girl and has_student:
        detected_beneficiary = 'girl_student'
    elif has_girl:
        detected_beneficiary = 'daughter'
    elif has_widow:
        detected_beneficiary = 'widow'
    elif has_farmer:
        detected_beneficiary = 'farmer'
    elif has_student:
        detected_beneficiary = 'student'
    elif has_woman:
        detected_beneficiary = 'women'
    elif has_senior:
        detected_beneficiary = 'senior_citizen'
    elif has_disabled:
        detected_beneficiary = 'differently_abled'

    # 3. Category matching (direct DB slugs: agriculture, education, health, housing, women, financial, employment, youth, elderly, disability)
    detected_category = None
    if _matches_any_root(tokens, [
        'scholarship', 'chhatravritti', 'wazifa', 'padhai', 'education', 'stipend', 'fees', 'school', 'college', 'exam', 'छात्रवृत्ति', 'वजीफा', 'पढ़ाई', 'शिक्षा', 'फीस',
        'kalvi', 'padippu', 'chaduvu', 'shikkha', 'porasuna', 'shikshan', 'கல்வி', 'படிப்பு', 'చదువు', 'শিক্ষা'
    ]):
        detected_category = 'education'
    elif _matches_any_root(tokens, [
        'kisan', 'fasal', 'khet', 'sinchai', 'tractor', 'fertilizer', 'beej', 'agriculture', 'krishi', 'mandi', 'khad', 'pmkisan', 'किसान', 'फसल', 'खेत', 'सिंचाई', 'ट्रैक्टर', 'खाद', 'बीज', 'कृषि',
        'vivasayi', 'uzhavar', 'raithu', 'rythu', 'chashi', 'krishak', 'shetkari', 'விவசாயம்', 'రైతు', 'কৃষি', 'शेतकरी'
    ]):
        detected_category = 'agriculture'
    elif _matches_any_root(tokens, [
        'health', 'swasthya', 'ayushman', 'ilaj', 'hospital', 'dawa', 'bimari', 'medical', 'clinic', 'operation', 'doctor', 'स्वास्थ्य', 'आयुष्मान', 'इलाज', 'अस्पताल', 'दवा', 'बीमारी', 'चिकित्सा',
        'maruthuvam', 'vaidhyam', 'arogya', 'chikitsa', 'மருத்துவம்', 'ఆరోగ్యం', 'স্বাস্থ্য'
    ]):
        detected_category = 'health'
    elif _matches_any_root(tokens, [
        'awas', 'makaan', 'ghar', 'housing', 'chhat', 'pmay', 'colony', 'shelter', 'आवास', 'मकान', 'घर', 'छत', 'बसेरा',
        'veedu', 'illu', 'bari', 'வீடு', 'ఇల్లు', 'বাড়ি'
    ]):
        detected_category = 'housing'
    elif _matches_any_root(tokens, [
        'beti', 'kanya', 'mahila', 'woman', 'women', 'ladli', 'matritva', 'pregnancy', 'garbhavati', 'sukanya', 'बेटी', 'कन्या', 'महिला', 'लाडली', 'मातृत्व', 'गर्भवती', 'सुकन्या',
        'ponnu', 'magal', 'kuthuru', 'ammayi', 'meye', 'mulgi', 'மகள்', 'கூతురు', 'মেয়ে'
    ]):
        detected_category = 'women'
    elif _matches_any_root(tokens, [
        'mudra', 'loan', 'vyapar', 'dukan', 'business', 'credit', 'subvention', 'bank', 'khata', 'jandhan', 'bima', 'dbt', 'paisa', 'paise', 'ऋण', 'लोन', 'मुद्रा', 'व्यापार', 'दुकान', 'सब्सिडी', 'बैंक', 'खाता', 'जनधन', 'बीमा',
        'kadan', 'appu', 'rin', 'karj', 'கடன்', 'అప్పు', 'ঋণ', 'कर्ज'
    ]):
        detected_category = 'financial'
    elif _matches_any_root(tokens, [
        'rojgar', 'naukri', 'job', 'skill', 'kaushal', 'training', 'apprentice', 'employment', 'placement', 'रोजगार', 'नौकरी', 'कौशल', 'प्रशिक्षण',
        'velai', 'udyogam', 'chakri', 'வேலை', 'ఉద్యోగం', 'চাকরি'
    ]):
        detected_category = 'employment'
    elif _matches_any_root(tokens, [
        'pension', 'bujurg', 'vriddha', 'elderly', 'senior', 'पेंशन', 'बुजुर्ग', 'वृद्धावस्था', 'वृद्ध',
        'ooyavudhiyam', 'vriddhapya', 'ஓய்வூதியம்', 'పెన్షన్'
    ]):
        detected_category = 'elderly'
    elif _matches_any_root(tokens, [
        'divyang', 'viklang', 'disabled', 'disability', 'udid', 'दिव्यांग', 'विकलांग',
        'matruthiranaligal', 'vikalamgulu', 'protibondhi', 'மாற்றுத்திறனாளிகள்'
    ]):
        detected_category = 'disability'

    # 4. Filter genuine discriminative keywords (leave out connector words)
    genuine_keywords = []
    for t in tokens:
        if t in ALL_CONNECTORS:
            continue
        if len(t) < 2:
            continue
        # Avoid redundant state words in the text search query if state is already captured
        if detected_state and t in detected_state.lower().split():
            continue
        genuine_keywords.append(t)

    # 5. Formulate clean search query
    clean_search_query = " ".join(genuine_keywords[:5]).strip()
    if not clean_search_query:
        # Fallback to category name if all words were connectors
        clean_search_query = detected_category or (tokens[0] if tokens else "welfare")

    return {
        "intent": "search_schemes",
        "beneficiary": detected_beneficiary,
        "category": detected_category,
        "state": detected_state,
        "genuine_keywords": genuine_keywords,
        "clean_search_query": clean_search_query
    }


def transcribe_audio_groq(audio_file_bytes, client_ip="127.0.0.1", filename="audio.webm", content_type="audio/webm"):
    """
    Tier 1 & Tier 2 cascading speech-to-text with Groq.
    Enforces an individual 9 RPM / 100 RPD ceiling per Whisper model.
    Tier 1: whisper-large-v3-turbo (fastest, 9 RPM / 100 RPD)
    Tier 2: whisper-large-v3 (failover fallback, 9 RPM / 100 RPD)
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        return None, {"error": "GROQ_API_KEY is not configured in backend/.env", "fallback_to_browser": True}

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {groq_api_key}"}

    scheme_prompt = (
        "Saral Niti, PM-KISAN, Ayushman Bharat, Pradhan Mantri Awas Yojana, "
        "DBT, Ration Card, Ladli Behna, Sukanya Samriddhi, scholarship, "
        "Jan Dhan, Jan Seva Kendra, Kisan Credit Card, kisan, pension, divyang, beti, "
        "vivasayi, uzhavar, raithu, shetkari, chashi, ponnu, meye, mulgi, kalvi, chaduvu"
    )

    models_to_try = [
        ("whisper-large-v3-turbo", "groq_whisper_turbo", 1),
        ("whisper-large-v3", "groq_whisper_large", 2)
    ]
    last_error = None
    rate_limit_hits = []

    for model_name, rate_group, tier_num in models_to_try:
        # Individual rate limiter ceiling per model: 9 RPM & 100 RPD globally, 5 RPM per IP
        allowed, retry_after, reason = acquire_rate_limit_slot(
            endpoint_group=rate_group,
            client_ip=client_ip,
            global_limit=GROQ_RPM_CEILING,
            client_limit=CLIENT_RPM_CEILING,
            window_sec=WINDOW_SECONDS,
            daily_limit=GROQ_RPD_CEILING
        )

        if not allowed:
            rate_limit_hits.append(f"{model_name} rate limit reached ({reason}, retry in {retry_after}s)")
            # This model's bucket is full - cascade to the next Whisper model!
            continue

        try:
            files = {
                "file": (filename, audio_file_bytes, content_type)
            }
            data = {
                "model": model_name,
                "temperature": 0.0,
                "prompt": scheme_prompt,
                "response_format": "json"
            }
            res = requests.post(url, headers=headers, files=files, data=data, timeout=12)
            if res.status_code == 200:
                result_json = res.json()
                raw_text = result_json.get("text", "").strip()
                if raw_text:
                    return {
                        "text": raw_text,
                        "model": model_name,
                        "tier": tier_num
                    }, None
            elif res.status_code == 429:
                last_error = f"Rate limit on {model_name} (HTTP 429)"
                continue
            else:
                last_error = f"Groq HTTP {res.status_code}: {res.text[:120]}"
        except Exception as e:
            last_error = str(e)
            continue

    # Both tiers are either rate-limited (9 RPM / 100 RPD each) or unavailable
    return None, {
        "status": "fallback",
        "fallback_to_browser": True,
        "message": "Cloud speech engines are at peak capacity (9 RPM / 100 RPD per model). Switching to browser speech recognition.",
        "details": last_error or "; ".join(rate_limit_hits)
    }


@voice_bp.route("/api/voice/transcribe", methods=["POST"])
def voice_transcribe():
    """
    POST /api/voice/transcribe
    Accepts an audio recording file or raw transcribed text.
    Executes cascading STT (guarded by 18 RPM ceiling) and dynamic schema extraction.
    Returns clean search query, extracted entities, and top matched schemes.
    """
    try:
        raw_transcript = None
        model_used = None
        tier_used = None
        client_ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr or "127.0.0.1"

        # 1. Check if raw text was passed (e.g. from Native Web Speech fallback or text test)
        if request.is_json:
            req_data = request.get_json(silent=True) or {}
            raw_transcript = req_data.get("text")
            model_used = "client-web-speech-api"
            tier_used = 3

        # 2. Check if audio file was uploaded
        if not raw_transcript and "file" in request.files:
            audio_file = request.files["file"]
            audio_bytes = audio_file.read()
            filename = audio_file.filename or "audio.webm"
            content_type = (audio_file.content_type or "audio/webm").lower().split(";")[0].strip()

            # Validation: Audio length and content-type sanity checks
            if len(audio_bytes) < 300:
                return jsonify({"error": "Audio clip too short or empty. Please speak for at least 1-2 seconds."}), 400

            if len(audio_bytes) > 6 * 1024 * 1024:
                return jsonify({"error": "Audio clip exceeds 6MB limit."}), 413

            # Groq cascading STT with 18 RPM rate limiter
            groq_res, groq_err = transcribe_audio_groq(
                audio_bytes, 
                client_ip=client_ip, 
                filename=filename, 
                content_type=content_type
            )

            if groq_res:
                raw_transcript = groq_res["text"]
                model_used = groq_res["model"]
                tier_used = groq_res["tier"]
            else:
                # Both cloud tiers exhausted or offline -> Fallback to client native STT
                return jsonify({
                    "status": "fallback",
                    "fallback_to_browser_stt": True,
                    "message": groq_err.get("message") if isinstance(groq_err, dict) else "Cloud speech engine busy.",
                    "details": groq_err
                }), 200

        if not raw_transcript:
            return jsonify({"error": "No audio file or text provided."}), 400

        # 3. Dynamic Schema Extraction & Stopword Removal (Anti-Hallucination Guard)
        schema = extract_dynamic_search_schema(raw_transcript)
        clean_query = schema["clean_search_query"]

        # 4. Search Database with Clean Genuine Terms & Category Prioritization
        schemes_collection = get_schemes_collection()
        matched_schemes = []
        search_mode = "keyword_match"

        if schemes_collection is not None:
            all_schemes = list(schemes_collection.find())
            scored = []

            for s in all_schemes:
                s_dict = scheme_to_dict(s)
                haystack = (
                    s_dict.get("title", "") + " " +
                    s_dict.get("description", "") + " " +
                    s_dict.get("category", "") + " " +
                    " ".join(s_dict.get("tags", [])) + " " +
                    s_dict.get("ministry", "")
                ).lower()

                score = 0
                for kw in schema["genuine_keywords"]:
                    if kw in haystack:
                        score += 2
                        if kw in s_dict.get("title", "").lower():
                            score += 3

                if schema["category"] and s_dict.get("category", "").lower() == schema["category"].lower():
                    score += 2

                if schema["state"]:
                    sch_state = (s_dict.get("state") or s_dict.get("eligibility", {}).get("state") or "all").lower()
                    if sch_state in (schema["state"].lower(), "all", "central"):
                        score += 1

                if score > 0:
                    scored.append((score, s_dict))

            scored.sort(key=lambda x: x[0], reverse=True)
            matched_schemes = [x[1] for x in scored[:24]]

            # Zero dead-end fallback: if no keyword matches but category detected, return top category schemes
            if not matched_schemes and schema["category"]:
                cat_matches = [
                    scheme_to_dict(s) for s in all_schemes 
                    if s.get("category", "").lower() == schema["category"].lower()
                ]
                matched_schemes = cat_matches[:24]
                search_mode = "category_fallback"

        return jsonify({
            "status": "ok",
            "model_used": model_used,
            "tier_used": tier_used,
            "raw_transcript": raw_transcript,
            "clean_search_query": clean_query,
            "search_mode": search_mode,
            "schema": schema,
            "matched_count": len(matched_schemes),
            "schemes": matched_schemes
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@voice_bp.route("/api/voice/normalize", methods=["POST"])
def voice_normalize():
    """
    POST /api/voice/normalize
    Extracts genuine keywords and dynamic schema directly from input text.
    """
    try:
        data = request.get_json(silent=True) or {}
        text = data.get("text", "").strip()
        if not text:
            return jsonify({"error": "Field 'text' is required."}), 400

        schema = extract_dynamic_search_schema(text)
        return jsonify({
            "status": "ok",
            "raw_text": text,
            "schema": schema
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
