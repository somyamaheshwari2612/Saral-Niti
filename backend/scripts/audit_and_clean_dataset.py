"""
Full-Dataset Automated Audit, Deduplication & Cleanup Script
Runs safely and idempotently across all ~4,800 records in data/schemes.json and SQLite.

Actions:
1. Decodes stray HTML entities (e.g. &#39;, &amp;) and fixes stray bullet/pipe clutter.
2. Deduplicates active schemes with identical normalized titles, keeping the record with
   the most specific official (.gov.in / .nic.in) URL rather than generic myscheme.gov.in.
3. Reports jargon-term counts and generic myscheme.gov.in fallback counts.
4. Rebuilds SQLite FTS5 index cleanly.
"""
import os
import sys
import re
import html
import json
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND = os.path.join(ROOT, "backend")
JSON_PATH = os.path.join(ROOT, "data", "schemes.json")
sys.path.insert(0, BACKEND)

from database import get_db_connection

JARGON_TERMS = [
    "greenfield", "non-corporate", "subvention", "erstwhile",
    "availing", "statutory", "pursuant", "notwithstanding"
]


def normalize_title(title):
    t = (title or "").lower().strip()
    t = re.sub(r'\bpradhan mantri\b', 'pm', t)
    t = re.sub(r'\bscheme\b|\byojana\b|\byojna\b', '', t)
    t = re.sub(r'[^a-z0-9]+', '', t)
    return t


def is_generic_url(url):
    u = (url or "").strip().lower().rstrip("/")
    return (not u) or u in (
        "https://www.myscheme.gov.in",
        "http://www.myscheme.gov.in",
        "https://myscheme.gov.in",
    )


def clean_text(val):
    if not val:
        return val
    s = html.unescape(str(val))
    # Fix stray OCR bullet inside rupee amounts (e.g. "1,50,0 • 00" -> "1,50,000")
    s = re.sub(r'(\d)\s*[•·]\s*(\d)', r'\1\2', s)
    # Fix accidental double-word typo
    s = re.sub(r'\bproviding provide\b', 'providing', s, flags=re.IGNORECASE)
    # Clean raw pipe delimiters into clean semicolon/newline readability
    s = re.sub(r'\s*\|\s*-\s*', '\n• ', s)
    s = re.sub(r'\s*\|\s*', ' • ', s)
    s = re.sub(r'[ \t]{2,}', ' ', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()


def run_audit_and_cleanup():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        schemes = json.load(f)

    cleaned_count = 0
    generic_url_count = 0
    jargon_counts = defaultdict(int)
    groups = defaultdict(list)

    for idx, s in enumerate(schemes):
        if s.get("is_active") is False:
            continue

        # 1. Clean text fields
        for field in ("description", "benefits"):
            orig = s.get(field) or ""
            new_val = clean_text(orig)
            if new_val != orig:
                s[field] = new_val
                cleaned_count += 1

        # 2. Audit generic URLs & jargon
        if is_generic_url(s.get("application_url")):
            generic_url_count += 1

        blob = ((s.get("description") or "") + " " + (s.get("benefits") or "")).lower()
        for term in JARGON_TERMS:
            if term in blob:
                jargon_counts[term] += 1

        norm = normalize_title(s.get("title"))
        if len(norm) >= 6:
            groups[norm].append(idx)

    # 3. Safe normalized-title deduplication
    deduped_ids = set()
    deduped_count = 0
    for norm, indices in groups.items():
        if len(indices) <= 1:
            continue
        # Score each candidate: prefer specific official URL, longer clean description, earlier ID
        def score_idx(i):
            item = schemes[i]
            specific = 0 if is_generic_url(item.get("application_url")) else 1
            has_ben = 1 if (item.get("benefits") or "").strip() else 0
            return (specific, has_ben, len(item.get("description") or ""), -i)

        ranked = sorted(indices, key=score_idx, reverse=True)
        for loser_i in ranked[1:]:
            schemes[loser_i]["is_active"] = False
            sid = str(schemes[loser_i].get("_id") or schemes[loser_i].get("slug") or "")
            if sid:
                deduped_ids.add(sid)
            deduped_count += 1

    # Save cleaned data/schemes.json
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(schemes, f, ensure_ascii=False, indent=2)

    # Sync changes into local SQLite database + rebuild FTS5
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT id, _id, slug, description, benefits FROM schemes")
    db_rows = cur.fetchall()
    by_key = {}
    for s in schemes:
        k1 = str(s.get("_id") or "")
        k2 = str(s.get("slug") or "")
        if k1:
            by_key[k1] = s
        if k2:
            by_key[k2] = s

    db_updates = 0
    for r in db_rows:
        rid, r_id_str, r_slug, r_desc, r_ben = r[0], str(r[1] or ""), str(r[2] or ""), r[3] or "", r[4] or ""
        src = by_key.get(r_id_str) or by_key.get(r_slug)
        if not src:
            continue
        new_active = 0 if src.get("is_active") is False else 1
        new_desc = src.get("description") or r_desc
        new_ben = src.get("benefits") or r_ben
        if new_desc != r_desc or new_ben != r_ben or new_active == 0:
            cur.execute(
                "UPDATE schemes SET is_active = ?, description = ?, benefits = ? WHERE id = ?",
                (new_active, new_desc, new_ben, rid),
            )
            db_updates += 1

    cur.execute("INSERT INTO schemes_fts(schemes_fts) VALUES('rebuild')")
    con.commit()

    active_remaining = sum(1 for s in schemes if s.get("is_active") is not False)
    print(f"=== Full-Dataset Audit Complete ===")
    print(f"Total records: {len(schemes)} | Active after dedup: {active_remaining}")
    print(f"Duplicates deactivated: {deduped_count}")
    print(f"Text fields cleaned (pipes / HTML entities / OCR bullets): {cleaned_count}")
    print(f"SQLite rows synced & FTS5 rebuilt: {db_updates}")
    print(f"Generic myscheme.gov.in URL fallbacks remaining: {generic_url_count}")
    print(f"Jargon term occurrences: {dict(jargon_counts)}")


if __name__ == "__main__":
    run_audit_and_cleanup()
