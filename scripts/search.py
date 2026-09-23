"""Full-text search over the local corpus DB (data/corpus.db, built by build_corpus.py).

Usage: python scripts/search.py "آخر الزمان" [--person kamal-khatib] [--from 2019] [--to 2021] [--limit 50]
Prints date, source, title, file path and a snippet for each hit.
"""
import argparse
import sqlite3
from pathlib import Path

from build_corpus import DB, norm

ap = argparse.ArgumentParser()
ap.add_argument("query")
ap.add_argument("--person")
ap.add_argument("--from", dest="frm", default="0000")
ap.add_argument("--to", default="9999")
ap.add_argument("--limit", type=int, default=50)
a = ap.parse_args()

con = sqlite3.connect(DB)
q = " ".join(f'"{w}"' for w in norm(a.query).split())
rows = con.execute(
    """SELECT i.date, i.source, i.title, i.file, snippet(fts, 2, '[', ']', ' … ', 20)
       FROM fts JOIN items i ON i.file = fts.file
       WHERE fts MATCH ? AND substr(i.date,1,4) BETWEEN ? AND ? AND (? IS NULL OR i.people LIKE '%'||?||'%')
       ORDER BY i.date LIMIT ?""", (q, a.frm, a.to, a.person, a.person, a.limit)).fetchall()
for d, src, title, f, snip in rows:
    print(f"{d} | {src} | {title}\n  corpus/{f}\n  {snip}\n")
print(f"{len(rows)} hits (limit {a.limit})")
