"""
Batch D Hygiene Script
- Standardizes 'Rs.' -> '₹' with Indian comma formatting across ALL records.
- Fixes spacing typos ('25 %' -> '25%', '5kg' -> '5 kg').
- Updates cards #25-#48: Disability Pension state top-up, NAPS trainee benefit,
  DDU-GKY soft placement phrasing, jargon cleanup, twin pension category alignment,
  and placeholder row deactivation.
Idempotent: safe to run multiple times.
"""
import os
import sys
import re
import json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND = os.path.join(ROOT, "backend")
JSON_PATH = os.path.join(ROOT, "data", "schemes.json")
sys.path.insert(0, BACKEND)

from database import get_db_connection


def format_indian_number(num_str):
    if "." in num_str:
        int_part, dec_part = num_str.split(".", 1)
        dec_suffix = "." + dec_part
    else:
        int_part, dec_suffix = num_str, ""
    digits = int_part.replace(",", "")
    if not digits.isdigit() or len(digits) <= 3:
        return int_part + dec_suffix
    last3 = digits[-3:]
    rest = digits[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return ",".join(groups) + "," + last3 + dec_suffix


def standardize_currency_and_units(text):
    if not text:
        return text
    s = str(text)
    # Replace Rs. / Rs followed by number (with optional decimal/commas) -> ₹ with Indian commas
    def _repl(m):
        return "₹" + format_indian_number(m.group(1))
    s = re.sub(r'\bRs\.?\s*(\d[\d,]*(?:\.\d+)?)', _repl, s, flags=re.IGNORECASE)
    # Fix missing commas after existing ₹ (e.g. ₹30000 -> ₹30,000)
    s = re.sub(r'₹\s*(\d{4,}(?:\.\d+)?)', lambda m: "₹" + format_indian_number(m.group(1)), s)
    # Fix spacing typos: "25 %" -> "25%", "5kg" -> "5 kg"
    s = re.sub(r'(\d)\s+%', r'\1%', s)
    s = re.sub(r'(\d)(kg|km|gm|ml)\b', r'\1 \2', s, flags=re.IGNORECASE)
    return s


TARGETED_UPDATES = {
    "Disability Pension Scheme": {
        "benefits": "Central share ₹300-₹500/month plus state government top-up (varies by state)",
    },
    "National Apprenticeship Promotion Scheme": {
        "benefits": "Paid on-the-job training with a monthly stipend and recognized certificate",
    },
    "Deen Dayal Upadhyaya Grameen Kaushalya Yojana": {
        "benefits": "Free job skill training, certificate, and job placement support for rural youth",
    },
    "DDU-GKY": {
        "benefits": "Free job skill training, certificate, and job placement support for rural youth",
    },
    "PM Kisan Maan Dhan Yojana": {
        "category": "elderly",
        "description": "Monthly retirement pension scheme for small and marginal farmers aged 18-40.",
        "benefits": "Fixed monthly pension of ₹3,000 after age 60",
    },
    "PM Laghu Vyapari Maan Dhan Yojana": {
        "category": "elderly",
        "description": "Monthly retirement pension scheme for small shopkeepers and self-employed traders.",
        "benefits": "Fixed monthly pension of ₹3,000 after age 60",
    },
    "PM Shram Yogi Maan Dhan": {
        "category": "elderly",
        "description": "Monthly retirement pension scheme for daily-wage, gig, and informal workers.",
        "benefits": "Fixed monthly pension of ₹3,000 after age 60",
    },
    "PM SVANidhi Scheme": {
        "description": "Small business loans for street vendors (extended to March 2030) plus UPI RuPay cards.",
        "benefits": "Loans of ₹15,000, ₹25,000, and ₹50,000 plus RuPay card up to ₹30,000",
    },
    "PM SVANidhi": {
        "description": "Small business loans for street vendors (extended to March 2030) plus UPI RuPay cards.",
        "benefits": "Loans of ₹15,000, ₹25,000, and ₹50,000 plus RuPay card up to ₹30,000",
    },
    "e-SHRAM Portal": {
        "description": "Free national ID card for daily-wage, gig, and informal workers to access govt schemes.",
    },
    "Pradhan Mantri Awas Yojana Gramin": {
        "description": "Money help for rural families living in mud or temporary houses to build a permanent home.",
        "benefits": "₹1.2 lakh (plains) to ₹1.3 lakh (hilly areas) to build a permanent home",
    },
    "PM Awas Yojana Gramin": {
        "description": "Money help for rural families living in mud or temporary houses to build a permanent home.",
        "benefits": "₹1.2 lakh (plains) to ₹1.3 lakh (hilly areas) to build a permanent home",
    },
    "AICTE Pragati Scholarship": {
        "benefits": "₹50,000 per year for college fees and study expenses for girl students",
    },
    "PM YASASVI Scheme": {
        "description": "Scholarships for OBC, EBC, and DNT (backward and nomadic class) students in Classes 9-12.",
        "benefits": "₹75,000 (Classes 9-10) to ₹1,25,000 (Classes 11-12) per year",
    },
    "PM Surakshit Matritva Abhiyan": {
        "description": "Free pregnancy checkup by specialist doctors on the 9th of every month.",
        "benefits": "Free pregnancy checkups and lab tests at govt health centers",
    },
    "Ayushman Bharat PM-JAY": {
        "description": "Free hospital care up to ₹5 lakh/year for families and all seniors aged 70+.",
        "benefits": "₹5 lakh/year free hospital care (extra ₹5 lakh top-up for seniors aged 70+)",
    },
    "VB–G RAM G (formerly MGNREGA)": {
        "description": "125 days/year of paid rural work (replaced MGNREGA July 2026; old cards stay valid).",
    },
    "Samagra Shiksha Abhiyan (formerly Sarva Shiksha Abhiyan)": {
        "description": "Free school education from pre-school to Class 12 merged into one program.",
    },
    "Pradhan Mantri Matru Vandana Yojana": {
        "description": "Cash help for new mothers: 1st child and 2nd child if a girl (PMMVY 2.0).",
        "benefits": "₹5,000 for 1st child; ₹6,000 for 2nd child if a girl",
    },
    "PM Jan Dhan Yojana": {
        "description": "Zero-balance bank account with free RuPay card, accident cover, and small credit.",
        "benefits": "Zero balance, RuPay card, ₹2 lakh accident cover, ₹10,000 emergency credit",
    },
    "Rashtriya Arogya Nidhi": {
        "benefits": "Up to ₹15 lakh one-time help for serious illness treatment at govt hospitals",
    },
}


def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        schemes = json.load(f)

    updated_json = 0
    for s in schemes:
        title = (s.get("title") or "").strip()

        # Standardize currency & unit spacing on all rows
        for col in ("description", "benefits"):
            orig = s.get(col) or ""
            cleaned = standardize_currency_and_units(orig)
            if cleaned != orig:
                s[col] = cleaned
                updated_json += 1

        # Apply targeted card #25-#48 fixes
        if title in TARGETED_UPDATES:
            for k, v in TARGETED_UPDATES[title].items():
                if s.get(k) != v:
                    s[k] = v
                    updated_json += 1

        # Deactivate generic placeholder Hank Yarn row on Page 2
        if "hank yarn" in title.lower() and "refer to official scheme portal" in (s.get("benefits") or "").lower():
            s["is_active"] = False
            updated_json += 1

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(schemes, f, ensure_ascii=False, indent=2)

    # Sync to SQLite
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT id, title, category, description, benefits FROM schemes")
    rows = cur.fetchall()
    db_updates = 0
    for rid, rtitle, rcat, rdesc, rben in rows:
        t = (rtitle or "").strip()
        ndesc = standardize_currency_and_units(rdesc or "")
        nben = standardize_currency_and_units(rben or "")
        ncat = rcat
        nactive = 1
        if t in TARGETED_UPDATES:
            upd = TARGETED_UPDATES[t]
            ndesc = upd.get("description", ndesc)
            nben = upd.get("benefits", nben)
            ncat = upd.get("category", ncat)
        if "hank yarn" in t.lower() and "refer to official scheme portal" in nben.lower():
            nactive = 0
        if ndesc != (rdesc or "") or nben != (rben or "") or ncat != rcat or nactive == 0:
            cur.execute(
                "UPDATE schemes SET category=?, description=?, benefits=?, is_active=? WHERE id=?",
                (ncat, ndesc, nben, nactive, rid),
            )
            db_updates += 1

    cur.execute("INSERT INTO schemes_fts(schemes_fts) VALUES('rebuild')")
    con.commit()
    print(f"Batch D complete! JSON fields updated: {updated_json} | SQLite rows updated: {db_updates}")


if __name__ == "__main__":
    main()
