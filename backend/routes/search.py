from flask import Blueprint, jsonify, request
import re
from database import get_schemes_collection, scheme_to_dict

search_bp = Blueprint("search", __name__)

# Bilingual Hindi (Devanagari) & Hinglish -> Canonical English Search Terms
BILINGUAL_SEARCH_MAP = {
    # Agriculture / Farmers
    "किसान": ["farmer", "kisan", "agriculture"],
    "खेती": ["agriculture", "farmer"],
    "फसल": ["crop", "fasal"],
    "कृषि": ["agriculture", "krishi"],
    "बीज": ["seed", "agriculture"],
    "खाद": ["fertilizer", "agriculture"],
    "kisan": ["farmer", "kisan"],
    "kheti": ["agriculture", "farmer"],
    "fasal": ["crop", "fasal"],
    # Education / Scholarships
    "छात्रवृत्ति": ["scholarship"],
    "छात्र": ["student", "scholarship"],
    "पढ़ाई": ["education", "scholarship"],
    "शिक्षा": ["education", "scholarship"],
    "विद्यार्थी": ["student"],
    "chhatravritti": ["scholarship"],
    "padhai": ["education", "scholarship"],
    "shiksha": ["education"],
    # Health / Insurance
    "स्वास्थ्य": ["health", "ayushman"],
    "इलाज": ["health", "medical"],
    "अस्पताल": ["hospital", "health"],
    "आयुष्मान": ["ayushman"],
    "बीमा": ["insurance"],
    "दवा": ["medicine", "health"],
    "swasthya": ["health"],
    "ilaj": ["health", "medical"],
    "bima": ["insurance"],
    # Housing
    "आवास": ["housing", "awas"],
    "मकान": ["housing", "awas"],
    "घर": ["housing", "awas"],
    "makan": ["housing", "awas"],
    "ghar": ["housing", "awas"],
    "awas": ["housing", "awas"],
    # Loans / Finance
    "लोन": ["loan", "mudra"],
    "ऋण": ["loan", "credit"],
    "कर्ज": ["loan"],
    "मुद्रा": ["mudra", "loan"],
    "व्यापार": ["business", "msme"],
    "karz": ["loan"],
    # Women & Child
    "महिला": ["women", "mahila"],
    "बेटी": ["girl", "women"],
    "मातृ": ["maternity", "women"],
    "गर्भवती": ["maternity", "women"],
    "विधवा": ["widow", "pension"],
    "mahila": ["women"],
    "beti": ["girl", "women"],
    "vidhwa": ["widow", "pension"],
    # Senior Citizens & Pension
    "पेंशन": ["pension"],
    "वृद्धा": ["elderly", "pension", "senior"],
    "बुजुर्ग": ["senior", "elderly", "pension"],
    "vriddha": ["elderly", "pension"],
    # Disability
    "दिव्यांग": ["disability", "divyang"],
    "विकलांग": ["disability"],
    "divyang": ["disability"],
    # Employment & Skill
    "रोजगार": ["employment", "skill"],
    "नौकरी": ["employment", "job"],
    "कौशल": ["skill", "training"],
    "बेरोजगार": ["unemployed", "employment"],
    "rozgar": ["employment", "skill"],
    "naukri": ["employment"],
    "kaushal": ["skill"],
}


def expand_bilingual_terms(query: str):
    """Returns a list of search terms: original query plus any mapped English equivalents."""
    terms = [query]
    q_lower = query.lower()
    mapped = []
    for src_term, targets in BILINGUAL_SEARCH_MAP.items():
        if src_term in q_lower:
            for t in targets:
                if t not in mapped:
                    mapped.append(t)
    # Add mapped terms after original query
    for m in mapped:
        if m.lower() != q_lower:
            terms.append(m)
    return terms


def _run_single_search(schemes_collection, term: str, limit: int = 50):
    results = []
    try:
        results = list(schemes_collection.find({"$text": {"$search": term}}).limit(limit))
    except Exception:
        results = []

    if not results:
        safe_query = re.escape(term)
        filter_query = {
            "$or": [
                {"title": {"$regex": safe_query, "$options": "i"}},
                {"description": {"$regex": safe_query, "$options": "i"}},
                {"tags": {"$regex": safe_query, "$options": "i"}},
                {"ministry": {"$regex": safe_query, "$options": "i"}}
            ]
        }
        results = list(schemes_collection.find(filter_query).limit(limit))
    return results


# GET /api/search?q=keyword
@search_bp.route("/api/search", methods=["GET"])
def search_schemes():
    try:
        query = request.args.get("q", "").strip()

        # ── INPUT VALIDATION ──
        # 1. Length check - prevent very long queries
        if len(query) > 100:
            return jsonify({"error": "Search query too long (max 100 characters)"}), 400

        # 2. Empty query - return empty result instead of querying DB
        if not query:
            return jsonify({
                "status": "ok",
                "query": "",
                "count": 0,
                "schemes": []
            })

        schemes_collection = get_schemes_collection()
        if schemes_collection is None:
            return jsonify({"error": "Database not connected"}), 500

        search_terms = expand_bilingual_terms(query)
        seen_keys = set()
        merged_results = []

        for term in search_terms:
            batch = _run_single_search(schemes_collection, term, limit=50)
            for item in batch:
                d = scheme_to_dict(item)
                dedup_key = str(d.get("_id") or d.get("slug") or d.get("title") or "")
                if dedup_key and dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    merged_results.append(d)
            if len(merged_results) >= 50:
                break

        merged_results = merged_results[:50]
        return jsonify({
            "status": "ok",
            "query": query,
            "normalized_terms": search_terms[1:] if len(search_terms) > 1 else [],
            "count": len(merged_results),
            "schemes": merged_results
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
