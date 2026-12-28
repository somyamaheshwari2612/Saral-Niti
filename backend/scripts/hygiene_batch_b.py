"""
Batch B Dataset Hygiene Script
Fixes stale/closed/renamed schemes, deduplicates Page-1 flagship entries,
corrects typos & categories, removes volatile hardcoded interest rates,
and rewrites bureaucratic jargon into plain everyday citizen English.

Idempotent: safe to run multiple times.
"""
import os
import sys
import json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND = os.path.join(ROOT, "backend")
sys.path.insert(0, BACKEND)

from database import get_db_connection

# Duplicate or closed schemes to mark inactive (is_active = 0)
DEACTIVATE_TITLES_AND_URLS = [
    ("PM Rozgar Protsahan Yojana", None),                 # Closed to new registrations
    ("Beti Bachao Beti Padhao", None),                    # Awareness campaign — NO individual cash form
    ("Pradhan Mantri Gram Sadak Yojana", None),           # Macro rural roads infrastructure — not citizen-applicable
    ("Digital India Programme", None),                    # Umbrella infrastructure programme — not citizen-applicable
    ("Pradhan Mantri Kisan Samman Nidhi", "myscheme"),    # Duplicate of id 4848 (pmkisan.gov.in)
    ("Pradhan Mantri Mudra Yojana", "myscheme"),          # Duplicate of id 4852 (mudra.org.in)
    ("Mid Day Meals Scheme", "myscheme"),                 # Duplicate of PM POSHAN (id 4869)
    ("Sukanya Samriddhi Yojana", "myscheme"),             # Duplicate of id 4854 (indiapost.gov.in)
]

# Targeted record updates keyed by exact original title (or updated title for idempotency)
UPDATES = [
    {
        "match_titles": ["Sarva Shiksha Abhiyan", "Samagra Shiksha Abhiyan (formerly Sarva Shiksha Abhiyan)"],
        "set": {
            "title": "Samagra Shiksha Abhiyan (formerly Sarva Shiksha Abhiyan)",
            "description": "Free school education for all children from pre-school to Class 12, merging earlier school schemes under one program.",
            "benefits": "Free textbooks, uniforms, school infrastructure, and quality education support",
            "application_url": "https://samagra.education.gov.in",
        },
    },
    {
        "match_titles": ["Mid Day Meal Scheme", "PM POSHAN (Mid Day Meal Scheme)"],
        "set": {
            "title": "PM POSHAN (Mid Day Meal Scheme)",
            "description": "Free cooked lunch every school day for children studying in government and government-aided schools.",
            "benefits": "Free daily nutritious meal in school to support health and attendance",
            "application_url": "https://pmposhan.education.gov.in",
        },
    },
    {
        "match_titles": [
            "Mahatma Gandhi National Rural Employment Guarantee Act",
            "VB–G RAM G (formerly MGNREGA)"
        ],
        "set": {
            "title": "VB–G RAM G (formerly MGNREGA)",
            "ministry": "Ministry of Rural Development",
            "description": "Guarantees 125 days of paid rural work per year (replaced MGNREGA on July 1, 2026; existing job cards remain valid).",
            "benefits": "Up to 125 days of paid work per year near home, sent directly to your bank account",
            "application_url": "https://nrega.nic.in",
        },
    },
    {
        "match_titles": ["PM Mudra Yojana"],
        "set": {
            "description": "Easy loans up to ₹20 lakh to start or grow a small shop or business — no property guarantee needed.",
            "benefits": "Shishu ₹50,000, Kishore ₹5 lakh, Tarun ₹10 lakh, Tarun Plus ₹10–₹20 lakh (repeat borrowers)",
            "application_url": "https://www.mudra.org.in",
        },
    },
    {
        "match_titles": ["PM SVANidhi Scheme", "PM SVANidhi"],
        "set": {
            "description": "Working loans for street vendors (extended to March 2030) plus UPI-linked RuPay credit cards.",
            "benefits": "Loans of ₹15,000, ₹25,000, and ₹50,000 with no guarantee, plus RuPay card up to ₹30,000",
            "application_url": "https://pmsvanidhi.mohua.gov.in",
        },
    },
    {
        "match_titles": ["Ayushman Bharat PM-JAY"],
        "set": {
            "description": "Free hospital care up to ₹5 lakh/year for eligible families — plus all citizens aged 70+ under Ayushman Vay Vandana.",
            "benefits": "₹5 lakh/year free hospital care (extra ₹5 lakh top-up for seniors aged 70+)",
            "application_url": "https://pmjay.gov.in",
        },
    },
    {
        "match_titles": ["PM Jan Dhan Yojana"],
        "set": {
            "description": "Zero-balance bank account with a free RuPay debit card, accident insurance, and small emergency loan.",
            "benefits": "Zero-balance account, free RuPay card, ₹2 lakh accident cover, up to ₹10,000 emergency credit",
        },
    },
    {
        "match_titles": ["Startup India"],
        "set": {
            "category": "employment",
            "description": "Tax relief, easier rules, and funding support to help Indians start and grow a new business.",
            "benefits": "Simpler business rules, patent fee discounts, and funding support for new businesses",
        },
    },
    {
        "match_titles": ["Pradhan Mantri Matru Vandana Yojana", "PM Matru Vandana Yojana"],
        "set": {
            "description": "Cash help for pregnant and new mothers for their first child, and for a second child if she is a girl (PMMVY 2.0).",
            "benefits": "₹5,000 for 1st child; ₹6,000 for 2nd child if a girl",
            "application_url": "https://pmmvy.wcd.gov.in",
        },
    },
    {
        "match_titles": ["PM Kisan Samman Nidhi"],
        "set": {
            "description": "Yearly ₹6,000 income support for all landholding farmer families (any plot size; tax-payer exclusions apply).",
            "benefits": "₹6,000 per year sent to your bank in 3 installments of ₹2,000",
        },
    },
    {
        "match_titles": ["Atal Pension Yojana"],
        "set": {
            "description": "Monthly retirement pension scheme for daily-wage, gig, and informal workers.",
            "benefits": "Fixed monthly pension of ₹1,000 to ₹5,000 after age 60",
        },
    },
    {
        "match_titles": ["Swachh Bharat Mission"],
        "set": {
            "description": "Money help for rural families to build a toilet at home.",
            "benefits": "₹12,000 money help to build a toilet",
        },
    },
    {
        "match_titles": ["PM Jeevan Jyoti Bima Yojana"],
        "set": {
            "benefits": "₹2 lakh life insurance cover for ₹436 per year",
        },
    },
    {
        "match_titles": ["PM Suraksha Bima Yojana"],
        "set": {
            "benefits": "₹2 lakh accidental death/disability cover for ₹20 per year",
        },
    },
    {
        "match_titles": ["National Scholarship Portal"],
        "set": {
            "benefits": "Scholarships of ₹1,000 to ₹20,000 per year sent to your bank",
        },
    },
    {
        "match_titles": ["Stand Up India"],
        "set": {
            "description": "Bank loans from ₹10 lakh to ₹1 crore to help SC/ST and women business owners start a brand-new business.",
            "benefits": "Bank loans of ₹10 lakh to ₹1 crore to start a brand-new business",
            "application_url": "https://www.standupmitra.in",
        },
    },
    {
        "match_titles": ["Sukanya Samriddhi Yojana"],
        "set": {
            "description": "Safe long-term government savings account for a daughter's education and future, with tax-free returns.",
            "benefits": "Tax-free savings & interest (80C) — check portal for current rate",
            "application_url": "https://www.indiapost.gov.in",
        },
    },
    {
        "match_titles": ["PM Awas Yojana Urban"],
        "set": {
            "description": "Helps eligible city families buy, build, or improve a permanent (pucca) house with government support.",
            "benefits": "Home-loan interest subsidy or housing support per active government guidelines (check portal)",
            "application_url": "https://pmaymis.gov.in",
        },
    },
    {
        "match_titles": ["Pradhan Mantri Matru Vandana Yojana", "PM Matru Vandana Yojana"],
        "set": {
            "description": "Maternity cash support for pregnant and lactating mothers for their first child, and for a second child if she is a girl (under PMMVY 2.0).",
            "benefits": "₹5,000 for the first child and ₹6,000 for a second child if it is a girl (paid directly to bank account)",
            "application_url": "https://pmmvy.wcd.gov.in",
        },
    },
    {
        "match_titles": ["Indira Gandhi National Old Age Pension"],
        "set": {
            "description": "Monthly pension support for senior citizens aged 60+ belonging to BPL households across India.",
            "benefits": "Central share ₹200–₹500/month plus state government top-up (total amount varies by state)",
            "application_url": "https://nsap.nic.in",
        },
    },
    {
        "match_titles": ["Pradhan Mantri Gram Sadak Yojana"],
        "set": {
            "category": "housing",
            "description": "Builds durable, all-weather roads connecting remote villages to towns, schools, markets, and hospitals.",
            "benefits": "All-weather rural road connectivity for unconnected habitations",
            "application_url": "https://pmgsy.nic.in",
        },
    },
]


def apply_sqlite_hygiene():
    con = get_db_connection()
    cur = con.cursor()
    deactivated = 0
    updated = 0

    for title, url_substr in DEACTIVATE_TITLES_AND_URLS:
        if url_substr:
            cur.execute(
                "UPDATE schemes SET is_active = 0 WHERE title = ? AND application_url LIKE ? AND is_active = 1",
                (title, f"%{url_substr}%"),
            )
        else:
            cur.execute(
                "UPDATE schemes SET is_active = 0 WHERE title = ? AND is_active = 1",
                (title,),
            )
        deactivated += cur.rowcount

    for rule in UPDATES:
        fields = rule["set"]
        set_sql = ", ".join(f"{k} = ?" for k in fields.keys())
        vals = list(fields.values())
        for t in rule["match_titles"]:
            cur.execute(f"UPDATE schemes SET {set_sql} WHERE title = ?", (*vals, t))
            updated += cur.rowcount

    # Rebuild FTS5 index so updated titles/plain-English copy are immediately searchable
    cur.execute("INSERT INTO schemes_fts(schemes_fts) VALUES('rebuild')")
    con.commit()
    print(f"[SQLite] Deactivated {deactivated} stale/duplicate rows, updated {updated} rows, rebuilt FTS5 index.")


def apply_json_hygiene(json_path):
    if not os.path.exists(json_path):
        return
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return

    changed = 0
    new_data = []
    for item in data:
        t = item.get("title", "")
        u = (item.get("application_url") or "").lower()

        # Drop closed/duplicate records cleanly or mark inactive
        drop = False
        for dtitle, durl in DEACTIVATE_TITLES_AND_URLS:
            if t == dtitle and (durl is None or durl in u):
                item["is_active"] = False
                changed += 1
                drop = True
                break

        for rule in UPDATES:
            if t in rule["match_titles"]:
                for k, v in rule["set"].items():
                    if item.get(k) != v:
                        item[k] = v
                        changed += 1
                break

        new_data.append(item)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(new_data, f, ensure_ascii=False, indent=2)
    print(f"[JSON] Updated {changed} field(s) in {json_path}")


if __name__ == "__main__":
    apply_sqlite_hygiene()
    for jp in [
        os.path.join(ROOT, "data", "schemes.json"),
        os.path.join(BACKEND, "data", "schemes.json"),
    ]:
        apply_json_hygiene(jp)
    print("Batch B hygiene complete!")
